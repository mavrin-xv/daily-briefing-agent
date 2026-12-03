#!/usr/bin/env python3
"""Zero-token health check of the briefing system. Prints ALERT lines, then OK lines.

Catches the quiet failures that make a daily agent lie to you:
  - gaps: a file that should exist every day (daily note, morning brief) is missing
    for one of the last N days. A gap is the usual sign of a silent scheduler crash.
  - ticker: the ticker's last tick is older than N minutes (scheduler dead or PC asleep).
  - freshness: a hand-kept file (priorities, open threads) has an "Updated: YYYY-MM-DD"
    line older than N days. Reads the date from the BODY, not the file mtime, because
    other scripts touch files and would reset mtime forever.
  - process: a PM2 process is not "online" (optional, skipped when pm2 is absent).
  - failed steps: steps that failed or were missed today according to the ticker state.

Usage:
  python3 health_check.py --config ticker.json            # human output
  python3 health_check.py --config ticker.json --json     # machine output
  python3 health_check.py --config ticker.json --strict   # exit 1 when any ALERT

Config: the same ticker.json, key "health" (see templates/ticker.example.json).
"""
import argparse, datetime as dt, json, re, shutil, subprocess, sys
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--date", help="pretend today is YYYY-MM-DD (testing)")
    a = ap.parse_args()
    cfg_path = Path(a.config).resolve()
    root = cfg_path.parent
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    h = cfg.get("health", {})
    today = dt.date.fromisoformat(a.date) if a.date else dt.date.today()
    now = dt.datetime.now() if not a.date else dt.datetime.combine(today, dt.datetime.now().time())
    alerts, lines = [], []

    # 1. daily gaps
    for g in h.get("daily_files", []):
        days = int(g.get("days", 3))
        missing = []
        for n in range(1, days + 1):
            d = (today - dt.timedelta(days=n)).isoformat()
            if not (root / g["path"].format(date=d)).exists():
                missing.append(d)
        if missing:
            alerts.append(f"{g.get('label', g['path'])} missing for {', '.join(missing)} (silent crash or day off?)")
        else:
            lines.append(f"{g.get('label', g['path'])}: no gaps in the last {days} days")

    # 2. ticker freshness
    st_path = root / cfg.get("state_dir", "state") / "ticker-state.json"
    state = {}
    try:
        state = json.loads(st_path.read_text(encoding="utf-8"))
        last = dt.datetime.fromisoformat(state["last_tick"])
        age = max(0, int((now - last).total_seconds() // 60))
        lim = int(h.get("ticker_max_age_min", 90))
        (alerts if age > lim else lines).append(f"ticker last tick {age} min ago (limit {lim})")
    except (OSError, ValueError, KeyError):
        alerts.append("ticker never ran (no state file): is it scheduled?")

    # 3. freshness markers in file bodies
    for f in h.get("freshness", []):
        p = root / f["path"]
        rx = re.compile(f.get("regex", r"^\*?Updated:\s*(\d{4}-\d{2}-\d{2})"), re.M)
        try:
            m = rx.search(p.read_text(encoding="utf-8"))
        except OSError:
            alerts.append(f"{f['path']} missing"); continue
        if not m:
            alerts.append(f"{f['path']} has no date line matching {rx.pattern}: cannot tell if it is stale")
            continue
        age = (today - dt.date.fromisoformat(m.group(1))).days
        lim = int(f.get("max_age_days", 3))
        (alerts if age >= lim else lines).append(f"{f['path']} updated {m.group(1)} ({age} d, limit {lim})")

    # 4. pm2 process
    proc = h.get("pm2_process")
    if proc:
        pm2 = shutil.which("pm2")   # full path, so pm2.cmd also works on Windows
        if not pm2:
            lines.append("pm2 not installed: process check skipped")
        else:
            try:
                out = subprocess.run([pm2, "jlist"], capture_output=True, text=True, timeout=30).stdout
                p = next((x for x in json.loads(out or "[]") if x.get("name") == proc), None)
                status = p["pm2_env"]["status"] if p else "missing"
                (lines if status == "online" else alerts).append(f"pm2 {proc}: {status}")
            except (OSError, ValueError, subprocess.TimeoutExpired) as e:
                alerts.append(f"pm2 check failed: {e}")

    # 5. today's failed / missed steps from ticker state
    day = state.get("days", {}).get(today.isoformat(), {})
    for name, s in day.get("status", {}).items():
        if s == "failed":
            alerts.append(f"step {name} failed today: {day.get('notes', {}).get(name, '')}")

    if a.json:
        print(json.dumps({"date": today.isoformat(), "alerts": alerts, "ok": lines}, indent=2))
    else:
        print(f"=== health {today.isoformat()} ===")
        for x in alerts:
            print(f"ALERT: {x}")
        for x in lines:
            print(f"ok: {x}")
    return 1 if (a.strict and alerts) else 0


if __name__ == "__main__":
    sys.exit(main())

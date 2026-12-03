#!/usr/bin/env python3
"""One ticker that runs your daily briefing steps and sends ONE summary per day.

Run it every 15-30 minutes from cron, PM2 or Task Scheduler. Each tick:
  1. takes a lock (a second copy exits at once, so parallel ticks never double-send),
  2. for every step in the config decides: done / pending / due / missed / failed,
  3. runs the due steps (subprocess, timeout, attempt cap per day),
  4. after `summary.at`, sends one summary that lists EVERY step with its status,
     so a skipped or failed step is visible instead of silent,
  5. alerts once per step per day on failure (never spams from a 30-min loop).
Idle ticks change nothing and print nothing (use --verbose to see the plan).

A step is "done" when its `expect` file exists for that date. Placeholders in
commands and paths: {date} (YYYY-MM-DD), {yesterday}, {root} (folder of the config),
{python} (the interpreter running the ticker, so configs work on Windows and Linux).

Usage:
  python3 ticker.py --config ticker.json            # normal tick
  python3 ticker.py --config ticker.json --status   # print today's step table, run nothing
  python3 ticker.py --config ticker.json --dry      # plan only, no commands, no Telegram
  python3 ticker.py --config ticker.json --force morning-brief   # rerun one step now
  python3 ticker.py --config ticker.json --date 2026-03-02 --status
  python3 ticker.py --config ticker.json --resend   # send today's summary again

Env: TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID (only needed when summary.send = "telegram").
Exit: 0 ok or idle, 1 a step failed or was missed this tick, 2 bad config.
"""
import argparse, datetime as dt, json, os, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from send_telegram import send as tg_send  # noqa: E402

ICON = {"done": "OK", "ran": "OK", "pending": "..", "due": "..", "failed": "FAIL",
        "missed": "MISS", "capped": "FAIL", "off": "off"}


def hm(s):
    h, m = s.split(":")
    return int(h), int(m)


def at_time(date, s):
    h, m = hm(s)
    return dt.datetime.combine(date, dt.time(h, m))


def fill(s, ctx):
    return s.format(**ctx) if isinstance(s, str) else s


class Ticker:
    def __init__(self, cfg_path, date=None, dry=False, verbose=False):
        self.cfg_path = Path(cfg_path).resolve()
        self.root = self.cfg_path.parent
        try:
            self.cfg = json.loads(self.cfg_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            self._die(f"config error: {e}")
        self.now = dt.datetime.now()
        self.date = dt.date.fromisoformat(date) if date else self.now.date()
        self.dry, self.verbose = dry, verbose
        sd = self.root / self.cfg.get("state_dir", "state")
        sd.mkdir(parents=True, exist_ok=True)
        self.state_path = sd / "ticker-state.json"
        self.log_path = sd / "ticker.log"
        self.lock_path = sd / "ticker.lock"
        self.state = self._load()
        self.ctx = {"date": self.date.isoformat(),
                    "yesterday": (self.date - dt.timedelta(days=1)).isoformat(),
                    "root": str(self.root), "python": sys.executable}
        self.failed_now = False

    @staticmethod
    def _die(msg):
        print(msg, file=sys.stderr)
        sys.exit(2)

    # state ------------------------------------------------------------
    def _load(self):
        try:
            return json.loads(self.state_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def save(self):
        if self.dry:
            return
        self.state["last_tick"] = self.now.isoformat(timespec="seconds")
        self.state_path.write_text(json.dumps(self.state, indent=2), encoding="utf-8")

    def log(self, msg):
        line = f"{self.now.isoformat(timespec='seconds')} {msg}"
        print(line)
        if not self.dry:
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(line + "\n")

    def day(self):
        d = self.state.setdefault("days", {}).setdefault(self.ctx["date"], {})
        d.setdefault("attempts", {}); d.setdefault("status", {}); d.setdefault("alerted", [])
        return d

    def prune(self, keep=14):
        days = self.state.get("days", {})
        for k in sorted(days)[:-keep]:
            del days[k]

    # lock -------------------------------------------------------------
    def lock(self):
        if self.lock_path.exists() and time.time() - self.lock_path.stat().st_mtime < 3600:
            if self.verbose:
                print("another tick holds the lock, exiting")
            return False
        if not self.dry:
            self.lock_path.write_text(str(os.getpid()))
        return True

    def unlock(self):
        if not self.dry and self.lock_path.exists():
            self.lock_path.unlink()

    # steps ------------------------------------------------------------
    def expect_path(self, step):
        e = step.get("expect")
        return (self.root / fill(e, self.ctx)) if e else None

    def classify(self, step):
        d = self.day()
        name = step["name"]
        if step.get("enabled", True) is False:
            return "off"
        if step.get("days") and self.date.strftime("%a").lower()[:3] not in [x.lower()[:3] for x in step["days"]]:
            return "off"
        ep = self.expect_path(step)
        if ep and ep.exists():
            return "done"
        if not ep and d["status"].get(name) == "ran":
            return "done"
        start = at_time(self.date, step.get("at", "00:00"))
        grace = dt.timedelta(hours=float(step.get("catch_up_hours", 6)))
        if self.now < start:
            return "pending"
        if d["attempts"].get(name, 0) >= int(step.get("max_attempts", 3)):
            return "capped"
        if self.now > start + grace:
            return "missed"
        return "due"

    def run_step(self, step):
        name = step["name"]
        d = self.day()
        cmd = [fill(c, self.ctx) for c in step["command"]]
        d["attempts"][name] = d["attempts"].get(name, 0) + 1
        self.log(f"run {name} (attempt {d['attempts'][name]}): {' '.join(cmd)}")
        if self.dry:
            return "due"
        try:
            r = subprocess.run(cmd, cwd=self.root, capture_output=True, text=True,
                               timeout=int(step.get("timeout_sec", 900)), encoding="utf-8", errors="replace")
            ok, tail = r.returncode == 0, ((r.stdout or "") + (r.stderr or "")).strip().splitlines()[-3:]
        except (OSError, subprocess.TimeoutExpired) as e:
            ok, tail = False, [str(e).splitlines()[0]]
        ep = self.expect_path(step)
        if ok and ep and not ep.exists():
            ok, tail = False, [f"exit 0 but expected output {ep.relative_to(self.root)} is missing"]
        status = "ran" if ok else "failed"
        d["status"][name] = status
        d.setdefault("notes", {})[name] = " | ".join(tail)[:300]
        self.log(f"  {name}: {status}{'' if ok else ' :: ' + d['notes'][name]}")
        if not ok:
            self.failed_now = True
            self.alert_once(name, f"[brief] step '{name}' failed on {self.ctx['date']}: {d['notes'][name]}")
        return status

    def alert_once(self, kind, text):
        d = self.day()
        if kind in d["alerted"]:
            return
        d["alerted"].append(kind)
        self.log(f"ALERT {kind}: {text}")
        if not self.dry and self.cfg.get("summary", {}).get("send") == "telegram":
            ok, err = tg_send(text)
            if not ok:
                self.log(f"  alert not delivered: {err}")

    # summary ----------------------------------------------------------
    def table(self):
        rows = []
        for step in self.cfg["steps"]:
            st = self.classify(step)
            d = self.day()
            note = d.get("notes", {}).get(step["name"], "")
            if st == "due" and d["status"].get(step["name"]) == "failed":
                st = "failed"   # will retry next tick, but the summary must say it failed
            rows.append((step["name"], st, note))
        return rows

    def compose(self, rows):
        s = self.cfg.get("summary", {})
        bad = [r for r in rows if r[1] in ("failed", "missed", "capped")]
        head = f"{s.get('title', 'Daily brief')} {self.ctx['date']}: " + (
            f"{len(bad)} step(s) need attention" if bad else "all steps ran")
        lines = [head, ""]
        for name, st, note in rows:
            extra = f" ({note})" if st in ("failed", "missed", "capped") and note else ""
            if st == "missed" and not note:
                extra = " (window passed, never ran: is the scheduler alive?)"
            lines.append(f"[{ICON.get(st, st)}] {name}: {st}{extra}")
        for inc in s.get("include", []):
            p = self.root / fill(inc["path"], self.ctx)
            n = int(inc.get("lines", 15))
            lines.append("")
            if p.exists():
                body = [l for l in p.read_text(encoding="utf-8").splitlines() if l.strip()][:n]
                lines.append(f"--- {inc.get('label', p.name)} ---")
                lines.extend(body)
            else:
                lines.append(f"--- {inc.get('label', p.name)}: file not found ({p.name}) ---")
        return "\n".join(lines)

    def maybe_summary(self, rows, resend=False):
        s = self.cfg.get("summary")
        if not s:
            return
        d = self.day()
        if d.get("summary_sent") and not resend:
            return
        if self.now < at_time(self.date, s.get("at", "09:00")) and not resend:
            return
        text = self.compose(rows)
        if self.dry or s.get("send", "stdout") == "stdout":
            print(text)
            ok, err = True, ""
        else:
            ok, err = tg_send(text)
        if ok:
            d["summary_sent"] = self.now.isoformat(timespec="seconds")
            self.log("summary sent")
        else:
            self.log(f"summary NOT sent: {err}")
            self.failed_now = True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True)
    ap.add_argument("--date")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--force", metavar="STEP")
    ap.add_argument("--resend", action="store_true")
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args()
    t = Ticker(a.config, a.date, a.dry, a.verbose)
    if "steps" not in t.cfg:
        Ticker._die("config has no 'steps' list")

    if a.status:
        for name, st, note in t.table():
            print(f"{ICON.get(st, st):>4}  {name:<20} {st:<8} {note}")
        return 0
    if not t.lock():
        return 0
    try:
        for step in t.cfg["steps"]:
            if a.force and step["name"] != a.force:
                continue
            st = "due" if a.force else t.classify(step)
            if t.verbose:
                print(f"plan {step['name']}: {st}")
            if st == "due":
                t.run_step(step)
            elif st in ("missed", "capped"):
                t.failed_now = True
                t.alert_once(step["name"], f"[brief] step '{step['name']}' {st} on {t.ctx['date']}")
        t.maybe_summary(t.table(), resend=a.resend)
        t.prune()
        t.save()
    finally:
        t.unlock()
    return 1 if t.failed_now else 0


if __name__ == "__main__":
    sys.exit(main())

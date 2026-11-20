#!/usr/bin/env python3
"""Find tasks you keep carrying over. Reads your daily notes, no state file needed.

A daily note is <dir>/YYYY-MM-DD.md with checklist lines:
    - [ ] call the supplier about the March invoice
    - [x] send the deck
For every open item in the latest note, counts how many consecutive earlier days the
same item was also open (fuzzy match: lowercase, punctuation stripped, token Jaccard
>= 0.6, so small rewording still counts). Also reports what was planned vs done today.

Rule this script exists for: an item open 3+ days in a row is no longer a task, it is a
decision you are avoiding. The evening review must force one of: do it first tomorrow,
schedule it with a date, delegate it, or delete it.

Usage:
  python3 carryover.py --notes notes/daily                # latest note vs history
  python3 carryover.py --notes notes/daily --date 2026-03-04 --threshold 3 --json
Exit: 0 always (it reports, it does not judge).
"""
import argparse, datetime as dt, json, re, sys
from pathlib import Path

ITEM = re.compile(r"^\s*[-*]\s+\[( |x|X)\]\s+(.+?)\s*$")


def norm(s):
    s = re.sub(r"\(carried.*?\)|\[\d+d\]", "", s.lower())
    return {w for w in re.findall(r"[a-z0-9Ѐ-ӿ]+", s) if len(w) > 2}


def same(a, b):
    return bool(a and b) and len(a & b) / len(a | b) >= 0.6


def read_items(p):
    if not p.exists():
        return None
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        m = ITEM.match(line)
        if m:
            out.append({"text": m.group(2), "done": m.group(1).lower() == "x", "tok": norm(m.group(2))})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--notes", required=True, help="folder with YYYY-MM-DD.md notes")
    ap.add_argument("--date", help="note to analyse (default: newest in folder)")
    ap.add_argument("--threshold", type=int, default=3)
    ap.add_argument("--lookback", type=int, default=14)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    folder = Path(a.notes)
    dates = sorted(p.stem for p in folder.glob("????-??-??.md"))
    if not dates:
        print(f"no YYYY-MM-DD.md notes in {folder}", file=sys.stderr)
        return 0
    day = dt.date.fromisoformat(a.date or dates[-1])
    today = read_items(folder / f"{day.isoformat()}.md") or []
    history = []
    for n in range(1, a.lookback + 1):
        history.append(read_items(folder / f"{(day - dt.timedelta(days=n)).isoformat()}.md"))

    report = []
    for it in today:
        if it["done"]:
            continue
        streak = 1
        for prev in history:
            if prev is None:          # no note that day: a gap does not break the streak
                continue
            if any(not p["done"] and same(p["tok"], it["tok"]) for p in prev):
                streak += 1
            else:
                break
        report.append({"item": it["text"], "days_open": streak, "force_decision": streak >= a.threshold})

    done = [i["text"] for i in today if i["done"]]
    res = {"date": day.isoformat(), "planned": len(today), "done": len(done), "open": len(report),
           "done_items": done, "open_items": sorted(report, key=lambda r: -r["days_open"])}
    if a.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0
    print(f"{res['date']}: {res['done']}/{res['planned']} done, {res['open']} open")
    for r in res["open_items"]:
        flag = "  DECIDE" if r["force_decision"] else ""
        print(f"  [{r['days_open']}d] {r['item']}{flag}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

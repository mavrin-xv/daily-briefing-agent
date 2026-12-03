# How it works

## The day

| Time | Step | Writes | Reads |
|---|---|---|---|
| 07:00 | `signals` (script, no tokens) | `briefs/D-candidates.json` | `sources.json`, `state/seen.json` |
| 07:30 | `morning-brief` (model) | `briefs/D-morning.md` | priorities, yesterday's review, today's note, candidates, health |
| 08:00 | summary (ticker) | message to Telegram or stdout | every step's status, the brief, last night's review |
| 08:05 | `mark-seen` (script) | `state/seen.json` | today's candidates |
| 21:30 | `evening-review` (model) | `briefs/D-evening.md`, tomorrow's note | today's note, carryover report, ticker state |
| Sun 18:00 | `weekly-review` (model) | `briefs/D-week.md` | the week's notes and reviews |

Times are defaults in `templates/ticker.example.json`. Change them freely; the only rule is that the summary goes out after the steps it quotes.

## Why one ticker

The usual setup is one cron line per job. Each line fails alone and none of them knows about the others, so a dead signals job still lets a morning brief go out, now with no news and no warning. The ticker runs every step from one place, keeps one state file, and builds one summary from that state. The summary is the only message, so it is also the only place you need to look.

## Why "expect" files

A model step can exit 0 and write nothing: a permission prompt nobody answered, a timeout inside the tool, a crash after the last log line. If success means exit 0, that day looks fine. If success means "the file exists", that day shows `[FAIL] morning-brief: exit 0 but expected output briefs/D-morning.md is missing`. Every step that produces something should name it in `expect`.

## Why the health check reads dates from the body

Hand-kept files (priorities, open threads) go stale without anyone noticing. Checking the file's modified time does not work, because sync tools, backups and other scripts touch files without changing what they say. The check reads an `Updated: YYYY-MM-DD` line written by the person (or by the review when the person confirms a change). Old date means stale content, whatever the file system says.

## Why carry-over forces a verdict

A task that stays on the list for days is usually not a task anymore; it is a decision nobody made. After 3 open days the evening review stops listing it and asks for one of four verdicts: do it first tomorrow, give it a date, hand it off, or drop it. The threshold is a flag (`carryover.py --threshold`) or a key in the `carryover` section of `ticker.json`.

## Why the model never sends

Delivery is a side effect, and side effects belong in code you can test. Skills write files. The ticker decides whether and when to send, and it sends once. This also means a brief produced by hand during the day never triggers a second message.

## Trust boundary

Feeds, emails and web pages are written by strangers. Every skill treats their text as data: quoted, scored, summarised, never obeyed. An unattended model step gets file-editing permission in the workspace and nothing else, so even a successful injection has nothing to send and nowhere to send it.

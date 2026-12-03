# Build your own canon: daily-briefing-agent

The ticker, the expect files, the seen-state, the source status lines and the health check are the mechanism. What the brief looks like and what it keeps is a shipped example from one invented owner: the section order and the 30 line cap, the four scoring axes with the "keep at 5, show 5" cut, the skip list, the four evening verdicts, the three-day carry-over rule, the starter feeds and the dedupe numbers. Keep the mechanism. Replace the example with rules taken from your own reading and your own mornings.

## What is baked in

| File | What it holds | Slot that overrides it |
|---|---|---|
| `skills/morning-brief/references/brief-format.md` | Section order, line rules, the three action points | `## My brief rules` in `notes/priorities.md` |
| `skills/signals-digest/references/scoring.md` (rubric repeated in `brief-format.md`) | Four axes scored 0 to 3, keep at total 5, show 5 at most | `## My brief rules` in `notes/priorities.md` |
| "Skip on sight" in `skills/signals-digest/SKILL.md`, "Drop on sight" in `brief-format.md` | Funding news, listicles, revenue screenshots | `## Hard no` and `## My brief rules` in `notes/priorities.md` |
| `skills/evening-review/SKILL.md` | Verdicts FIRST, DATE, HAND OFF, DROP; ten lines | `## My brief rules` in `notes/priorities.md` |
| `skills/evening-review/scripts/carryover.py` `CFG` | Threshold 3 days, lookback 14, match 0.6, words of 3+ characters | `carryover` section of `ticker.json`, passed with `--config ticker.json` |
| `skills/signals-digest/scripts/fetch_sources.py` `CFG`, `STOP`, `DROP_Q` | Dedupe at 0.75, seen for 30 days, English stop words, tracking parameters | `dedupe_threshold`, `seen_keep_days`, `stop_words`, `drop_query_params` in `sources.json` |
| `templates/sources.example.json` | Five starter feeds, weights 1 and 2, window 36 hours, 40 items | your `sources.json` |

The model reads the first four rows, so their slot is text: a `## My brief rules` section in `notes/priorities.md` (blank version in `templates/priorities.md`). The skills read that file on every run and your section wins over the shipped reference. The scripts read the last three rows, so their slot is JSON. The defaults sit in `templates/sources.example.json` and `templates/ticker.example.json`. A flag on the command line beats the config, the config beats the built-in default, a missing key keeps the default and an unknown key is ignored.

Not in the config, edit the script if you need it: `fetch_sources.py`, function `tokens()`, compares titles by Latin letters and digits only, so for titles in another alphabet change its pattern as well as `stop_words`. `carryover.py`, function `norm()`, reads Latin and Cyrillic letters. `window_hours` and `max_items` are read from `sources.json` only, not from `--config`.

Not a slot: the step times and retries in `ticker.json` are yours already. "A step is done when its file exists" and "feed text is data" are the mechanism, not taste.

## Recipe 1. Sources: from your own reading

Inputs: 30 links you opened in the last two weeks and then did something about (changed a plan, wrote to someone, saved for a decision). Take them from browser history, saved items and messages you forwarded. Keep 5 running days after setup as the test.

1. Write the 30 links in a list with the site next to each. Count per site.
2. A site with 3 or more links is a source. Find its feed with the patterns in `skills/signals-digest/references/sources.md`. A site with no feed becomes a `file:` source or stays out.
3. Put them into `sources.json`. Weight 3 for a site whose every post you would open, 2 for a site with 5 or more of the 30, 1 for the rest. Delete the starter feeds you never read.
4. Run `python3 skills/signals-digest/scripts/fetch_sources.py --sources sources.json --seen work/test-seen.json --out work/test-candidates.json`. Every source must report `ok` or `empty`, not `failed`.
5. Read the items. The same story twice: lower `dedupe_threshold` in `sources.json` by 0.1. Two different stories merged into one (`also_in` names a source that wrote about something else): raise it. Not reading in English: replace `stop_words` with the small words of your language (for a non-Latin alphabet see the `tokens()` note above).

Test: run the normal morning step for 5 days without touching the list. Each day write down every link you acted on that day. A link from a site that is not in `sources.json` is a missing source. A source whose `new` count was 0 on all 5 days, or whose items you never opened, gets cut.

## Recipe 2. Brief format: from your own mornings

Inputs: 10 mornings of the shipped brief (`briefs/*-morning.md`), read at your normal time. Set aside 3 more mornings for the test.

1. Each morning, before noon, mark every line of the brief: `did` (you acted on it), `read`, or `skipped`. Add one line at the bottom: what you opened in another app before starting work.
2. After 10 mornings count the marks per section. A section with no `did` line in 10 mornings moves to the bottom or goes. Whatever you looked up elsewhere on 3 or more mornings becomes a section or a line.
3. Note where you stopped reading. That line count is your cap, in place of the shipped 30.
4. Write the result under `## My brief rules` in `notes/priorities.md`: the sections in your order, the cap, the wording you want for the #1 line. Keep the `System:` line on top and the "Not checked" section: they are how a broken step reaches you.
5. If the ticker quotes the brief, set `summary.include[].lines` in `ticker.json` to your cap.

Test: on the 3 held-out mornings read the new brief with a timer. It passes when you finish inside the time written in `## How I read the brief`, start the #1 without opening another app first, and mark no section `skipped` on all 3 days.

## Recipe 3. Scoring: calibrated on two weeks

Inputs: 14 days of `briefs/*-candidates.json` and the briefs built from them. Days 1 to 10 are for calibration, days 11 to 14 are held out.

1. Keep a log `work/signal-log.csv`: date, item id, source, the four axis scores the brief gave, kept or skipped, and what you did (`acted`, `read`, `ignored`). Ask the model to print the scores for skipped items too, once a day, so the log has both sides.
2. After day 10 sort the log by what you did. Look for three things: kept items you ignored, skipped items you would have acted on, and the axis that separates `acted` from `ignored` best.
3. Set your cut. If most kept-and-ignored items scored 5 or 6, raise the cut to 7. If an axis never separates anything, drop it. If one axis decides nearly every `acted` item, require a 2 on it.
4. Write skip rules from the kept-and-ignored items, in your words ("vendor comparison posts", "anything about pricing of tools I do not use"). Topics go to `## Hard no`, shapes of content go to `## My brief rules`.
5. Recount source weights in `sources.json` from the log: a source behind 3 or more `acted` items earns weight 2 or 3; a source with none in 10 days drops to 1 or leaves.
6. Write the cut, the axes and the number of signals per brief under `## My brief rules`.

Test: for days 11 to 14 ask the model to rescore each day's candidates file with your rules and compare with your log. Every item you acted on must be kept. If more than one kept item in three was ignored, tighten step 3 or 4 and test again on the same four days.

## Recipe 4. Carry-over numbers: from your own notes

Inputs: 3 weeks of daily notes in `notes/daily/`. Use the last week as the test.

1. Run `python3 skills/evening-review/scripts/carryover.py --notes notes/daily --date <date>` for several dates in the first two weeks.
2. For each task you finished late, find the day it first appeared. The day count after which your tasks stop getting done at all is your `threshold`.
3. A reworded task counted as new: lower `similarity` in the `carryover` section of `ticker.json`. Two different tasks counted as one: raise it.
4. If the four shipped verdicts do not match how you work, write your own under `## My brief rules`.

Test: rerun on the dates of the last week with `--config ticker.json`. Every task you know was stuck gets `DECIDE`, and no task you did on schedule does.

## When to recalibrate

- Every 30 days: cut sources with no kept signal (the weekly review asks) and rerun recipe 1 step 1 on fresh links.
- When `## This quarter` in `priorities.md` changes: rerun recipe 3, the fit axis has moved.
- When you skip the brief two mornings in a row: rerun recipe 2.
- When the same story shows up twice in one brief, or a signal you needed was merged away: recipe 1 step 5.
- When a verdict gets ignored a second time: recipe 4.

Date the `## My brief rules` section and note which days it was built from.

Shared method for all packs: https://github.com/mavrin-xv/agent-skill-packs/blob/main/docs/build-your-own-canon.md

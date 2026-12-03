---
name: evening-review
description: Closes the day in ten lines - what was planned vs done, items carried over 3+ days forced into a decision, what tomorrow's #1 is, and anything that broke. Also runs a weekly mode (commitments kept, slippage, next week's top 3). Use when the user says "evening review", "end of day", "wrap up the day", "what did I get done", "plan tomorrow", "weekly review", "how did the week go", or when the brief-ticker runs it at night.
---

# Evening review

The morning brief is only as good as the evening that fed it. This skill turns the day into three facts (done, not done, why) and one decision (tomorrow's #1), and it refuses to let a task slide silently for a fourth day.

## Inputs

- Today's daily note `notes/daily/{date}.md` (checklist lines `- [ ]` / `- [x]`).
- Carry-over report: `python3 scripts/carryover.py --notes notes/daily --date {date} --json`
- This morning's brief `briefs/{date}-morning.md`: what the #1 was.
- `notes/priorities.md`: quarter goals and open decisions.
- Ticker state: `python3 ../brief-ticker/scripts/health_check.py --config ticker.json --json` for steps that failed today.
- Optional: session logs, commit history, sent mail, calendar, if the session has them. Say which ones were used.

## Daily procedure

1. **Duplicate guard.** If `briefs/{date}-evening.md` exists and no rerun was asked for, show it and stop.
2. **Run** `scripts/carryover.py`. It gives planned, done, and every open item with `days_open`.
3. **Score the day honestly.** `Done: x/y`. Was the morning #1 done? Yes or no, no "partly".
4. **Force decisions.** For each item with `force_decision: true` (open 3+ days), write one of four verdicts and nothing else:
   - `FIRST` it becomes tomorrow's #1,
   - `DATE` it gets a calendar date and leaves the daily list,
   - `HAND OFF` to a named person or tool,
   - `DROP` it was never going to happen; say why in five words.
   If the owner is in the session, ask once with the four options. If running unattended, propose one and mark it `(proposed)`.
   The four verdicts and the 3 day rule are a shipped example. A `## My brief rules` section in `notes/priorities.md` wins, and the numbers can be set in the `carryover` section of `ticker.json` (add `--config ticker.json` to the script call): see `docs/build-your-own-canon.md` in the pack repo.
5. **Name the blocker** for the morning #1 if it was not done, in one line: waiting on someone, unclear next step, avoided, or no time. "Avoided" is a valid and useful answer.
6. **Tomorrow's #1.** One verb, one object. Write it into tomorrow's note `notes/daily/{tomorrow}.md` as the first unchecked item (create the note from `templates/daily-note.md` if missing) so the morning brief finds it.
7. **System line.** Failed or missed steps today, from the ticker state. One line each. If none, `System: ok`.
8. **Write** `briefs/{date}-evening.md` in the format below. Append the same block under `## Evening review` in today's note.

## Weekly mode

Trigger: "weekly review", Sunday run from the ticker (`days: ["sun"]`), or the user asks how the week went.

1. Read the last 7 daily notes and evening reviews.
2. Commitments: every #1 of the week, done or not. Hit rate `x/7`.
3. Slippage: items with the longest `days_open`, and the blocker pattern if one repeats ("avoided" three times is the finding of the week).
4. Open decisions from `priorities.md` that did not move this week.
5. Next week: top 3, each tied to a quarter goal. Update `Updated:` in `priorities.md` only if the owner confirms changes.
6. Write `briefs/{date}-week.md`. Max 25 lines.

## Output (daily)

```
# Evening review, <date>
Done: 3/5. Morning #1: done | not done (<blocker>)
Carried 3+ days:
- Call Northwind Bakery (4d): FIRST
- Saturday stall decision (3d): DATE Thu 5 Mar (proposed)
Tomorrow #1: Call Northwind Bakery before 11:00
Note: <one observation, optional>
System: ok
```

## Hard rules

- Ten lines for the daily review. A long review is a review nobody reads twice.
- Never mark something done without a checked box, a file, a sent message or the owner's word. "Probably done" is "not done".
- No pep talk, no praise lines, no "great progress". The owner wants the scoreboard.
- A carried item never gets a fifth day without a verdict.
- Rules that should outlive the week (a repeated blocker, a source that keeps failing) go to the owner as a proposal, not straight into `priorities.md`.

## Failure modes

| Symptom | Fix |
|---|---|
| No checklist in the daily note | ask for three lines of what happened, or read the session log; say the score is from memory |
| Carry-over misses a reworded task | the match is fuzzy (Jaccard 0.6, `similarity` in the `carryover` config section); tell the owner to keep the first three words stable |
| Every task is "carried" | the daily list is too long; propose max 5 items per day |

# Morning brief format

> Shipped example. Replace with your own: see docs/build-your-own-canon.md in the pack repo.
> Your own version goes under `## My brief rules` in `notes/priorities.md`; when that section exists, it wins over this file.

## Layout (fixed order)

```
# Morning brief, <Weekday> <D> <Mon> <YYYY>

System: ok | <n> alert(s). <one line per alert, plain words, what it breaks>

**#1 today:** <verb + object + time>. <why, one clause>

## Today
1. <#1 again, short>
2. <tied to priority or meeting>
3. <tied to priority or meeting>

## Decisions waiting on you
- <decision>: <what it waits on>. <input now available? suggested default + what it rests on>

## Signals (<n> new, <k> sources ok, <f> failed: <names>)
1. **<one-line claim>** <why it matters to goal X>. Action: <one action | no action this week>. Source: <name>, <link>

Skipped as off-profile: <n> (<two examples>)

## Not checked
- <input>: <reason>
```

Rules for the layout:
- Headings stay even when a section is empty; write `none` under it. A reader learns where to look.
- Alerts say what they break ("pipeline numbers are from Friday"), not only what failed.
- One link per signal. No raw tracking URLs: use the canonical URL from the candidates file.

## Signal scoring rubric

Score every candidate 0 to 3 on each axis against `priorities.md`. Keep items with total >= 5, max 5 items, highest first.

| Axis | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| Fit | unrelated to any goal | same industry | touches a quarter goal | directly changes how a goal gets done |
| Actionable | nothing to do | someday | this month | this week, a concrete step |
| New | already known / seen | rehash with a new angle | new for the owner | new for the market |
| Proof | rumor, no source | single post | named company or data | primary source (release notes, filing, docs) |

Tie-breakers: an item carried by more sources (`also_in` in the candidates file) ranks higher; then newer.

Drop on sight: items that break a `## Hard no`, pure funding/stock news with no action, listicles with no primary source, anything whose only claim is a revenue screenshot.

## The three action points (when a signal earns more space)

A signal can carry three bullets instead of one action line. Keep them only for the top 1 to 2 signals on a quiet day:
1. **Do:** a concrete step in your system this week (a test, a page, a message).
2. **Money angle:** only when it is natural. A specific offer and price, or skip the bullet. Never force one.
3. **Zoom out:** what the signal means for the market or the owner's position.

## Filled example

See `examples/sample-morning-brief.md` in the repo root (invented coffee roaster).

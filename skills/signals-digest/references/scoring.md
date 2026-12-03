# Signal scoring

> Shipped example. Replace with your own: see docs/build-your-own-canon.md in the pack repo.
> Your own version goes under `## My brief rules` in `notes/priorities.md`; when that section exists, it wins over this file.

Score against `notes/priorities.md`, not against what is interesting in general. The question is "would this owner do something different this week?"

| Axis | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| Fit | unrelated to any goal | same industry | touches a quarter goal | directly changes how a goal gets done |
| Actionable | nothing to do | someday | this month | this week, a concrete step |
| New | already known or seen | rehash, new angle | new for the owner | new for the market |
| Proof | rumor, no source | single post or opinion | named company or real data | primary source: release notes, docs, filing |

Keep total >= 5. Max 5. Weight-3 sources are shown even below 5, tagged `watch`.

## Worked examples (invented)

| Item | Fit | Act | New | Proof | Total | Verdict |
|---|---|---|---|---|---|---|
| "Roaster supply marketplace opens EU wholesale accounts" (official blog) | 3 | 3 | 2 | 3 | 11 | keep #1 |
| "10 coffee trends for 2026" (listicle) | 1 | 0 | 0 | 0 | 1 | skip: listicle |
| "Startup raises seed round for cafe POS" | 1 | 0 | 1 | 2 | 4 | skip: funding, no action |
| "Green bean prices up, per trade association report" | 2 | 2 | 1 | 3 | 8 | keep: pricing decision is open |

## Writing the "why it matters" line

Name the goal. "Relevant to your business" is filler. "Fits Q1 goal 2 (guide as lead source)" tells the owner why it is in front of them.

## Writing the action

One verb, one object, an effort estimate when it helps. "Look into this" is not an action. "Add the gate fields to the guide page, 20 min" is. When there is no action, write "no action, watch" and keep the item only if it scored 3 on Fit.

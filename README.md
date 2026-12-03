![daily-briefing-agent](assets/banner.png)

# daily-briefing-agent

**A chief-of-staff agent for solo founders and operators: a two-minute morning brief, an evening review, a signals digest from feeds you pick, and one Telegram message a day.**

Your daily AI brief stops working quietly, and you keep reading confident summaries built on two-day-old data. This pack prints every failed step at the top of the message.

![License: MIT](https://img.shields.io/badge/license-MIT-blue) ![Works with Claude Code](https://img.shields.io/badge/works%20with-Claude%20Code-orange) ![Python 3.8+ stdlib](https://img.shields.io/badge/python-3.8%2B%20stdlib-green)

```bash
git clone https://github.com/mavrin-xv/daily-briefing-agent && cd daily-briefing-agent
./install.sh --workspace ~/briefing      # skills + a ready briefing folder
```

<!-- install-notes:start -->
Other ways in: as a Claude Code plugin, run `/plugin marketplace add mavrin-xv/daily-briefing-agent` and then `/plugin install daily-briefing-agent@daily-briefing-agent`. For Codex or another agent that reads `SKILL.md`, run `./install.sh --workspace DIR` (it also copies `skills/` and `templates/` into DIR) and start the agent inside DIR: every path in the skills is relative to that folder. In `ticker.json`, replace the `claude -p ... --permission-mode acceptEdits` commands with your agent's non-interactive command and the same prompt (for Codex, `codex exec`). On Windows, run `install.sh` from Git Bash or WSL and type `py -3` where these docs say `python3`.
<!-- install-notes:end -->

## For agents: start here

Needs Python 3.8+ (standard library only) and nothing else to try it. Telegram is optional (`TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`; `"send": "stdout"` works without them). Scheduled model steps call `claude -p` and cost tokens every day. Do not install a cron, PM2 or Task Scheduler entry until the owner has read a brief made by hand.

1. Install with a workspace (above) and work inside it: `notes/`, `briefs/`, `state/`, `ticker.json` and `sources.json` are all relative to that folder.
2. Prove it works offline: from `examples/` in the clone, run the commands in [AGENTS.md](AGENTS.md) and `python3 ../skills/brief-ticker/scripts/ticker.py --config ticker.demo.json`. The demo prints one `[FAIL]` step on purpose, exits 1 and writes today's files into `examples/out/`.
3. Read `skills/morning-brief/SKILL.md` first, then `skills/brief-ticker/SKILL.md` for the schedule. `evening-review`, `signals-digest` and `situation-brief` are called from those two or on request.
4. Ask the owner: their business and the 3 goals for this quarter, open decisions with deadlines, topics and competitors to track, 5 to 10 feeds they already read, the hour they read the brief, and whether it goes to Telegram or stays on screen.
5. Fill the slots for them, not the shipped example: `notes/priorities.md`, `sources.json` (replace every starter feed), today's note in `notes/daily/` from `templates/daily-note.md`, and the times in `ticker.json`. [docs/build-your-own-canon.md](docs/build-your-own-canon.md) has a recipe and a test for each. Then run `python3 skills/brief-ticker/scripts/ticker.py --config ticker.json --dry --verbose`, write the first brief by hand with the `morning-brief` skill, and show it to the owner.

## What it solves

| Pain | What the pack does |
|---|---|
| Morning starts in five apps and the inbox decides your day | `morning-brief`: one page, health first, then the **#1 action**, then decisions waiting on you |
| The same task slides for a week and nobody says so | `evening-review` finds items open 3+ days and forces one verdict: first, date, hand off or drop |
| News digests are forty links, half of them the same story | `signals-digest`: a script fetches, dedupes across sources and remembers what you saw; the model keeps only items that touch your goals, each with an action |
| A feed dies and you notice a month later | Every source is reported `ok`, `empty` or `failed` in every digest |
| Four cron jobs, one crashes, the others keep sending | `brief-ticker`: one scheduler entry, catch-up after sleep, retries with a cap, one summary that lists every step as `[OK]`, `[FAIL]` or `[MISS]` |
| "Brief me on this client" means ten minutes of scrolling notes | `situation-brief`: 15 lines, where it stands, open questions, risks, next move, with sources |

## What's inside

| Skill | What it does | Say |
|---|---|---|
| [morning-brief](skills/morning-brief/SKILL.md) | Health check, #1 action, today's top 3, waiting decisions, scored signals, what was not checked | "morning brief", "what's my day" |
| [evening-review](skills/evening-review/SKILL.md) | Done vs planned, forced verdicts on stuck items, tomorrow's #1 written into tomorrow's note; weekly mode | "evening review", "weekly review" |
| [signals-digest](skills/signals-digest/SKILL.md) | RSS, Atom, Reddit, YouTube, GitHub releases, newsletters: fetch, dedupe, seen-state, score against your goals | "signals", "what's new in my niche" |
| [situation-brief](skills/situation-brief/SKILL.md) | One subject before a call: state, last change, open questions, risks, next move | "brief me on Northwind" |
| [brief-ticker](skills/brief-ticker/SKILL.md) | The scheduler: one tick every 30 min, lock, caps, catch-up, one summary, zero-token health check, Telegram | "schedule my brief", "the brief didn't arrive" |

Scripts (Python standard library, each with `--help`): `ticker.py`, `health_check.py`, `send_telegram.py`, `fetch_sources.py`, `carryover.py`.

## Quick start

1. Install and create a workspace:
   ```bash
   ./install.sh --workspace ~/briefing
   cd ~/briefing
   ```
2. Fill in `notes/priorities.md` (goals, open decisions, topics you track) and put your feeds in `sources.json`.
3. Ask for a brief in Claude Code, inside the workspace:
   ```
   > morning brief
   ```
4. When it reads right, schedule it (see `skills/brief-ticker/references/scheduling.md`) and set `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`.

Try it offline first, with the invented coffee roaster in `examples/`:

```bash
cd examples
python3 ../skills/brief-ticker/scripts/ticker.py --config ticker.demo.json
```

Sample summary (the full brief is in `examples/sample-morning-brief.md`):

```
Morning brief 2026-03-02: 1 step(s) need attention

[OK] signals: done
[OK] morning-brief: done
[FAIL] crm-export: capped (CRM API returned 401: token expired)
[..] evening-review: pending

--- Brief ---
# Morning brief, Mon 2 Mar 2026
System: 1 alert. Step crm-export failed (CRM token expired). Pipeline numbers below are from Friday.
**#1 today:** Call Northwind Bakery before 11:00. Open 4 days; today you either call or drop the lead.
```

## How it works

```
 every 30 min (cron / PM2 / Task Scheduler)
        |
        v
 +--------------+   lock, classify each step: off / pending / due / done / missed / capped
 |  ticker.py   |--------------------------------------------------------------+
 +--------------+                                                              |
   | 07:00          | 07:30                       | 21:30                      |
   v                v                             v                            |
 fetch_sources.py   morning-brief skill           evening-review skill         |
 (feeds -> dedupe   reads priorities, notes,      carryover.py -> verdicts,    |
  -> seen-state)    candidates, health_check.py   tomorrow's #1 into the note  |
   |                |                             |                            |
   v                v                             v                            |
 briefs/D-candidates.json  briefs/D-morning.md    briefs/D-evening.md          |
                            \__________ expect files prove each step ran ______/
                                              |
                                  08:00  one summary: every step's status
                                         + brief excerpt -> Telegram or stdout
```

Two rules hold it together. A step is done only when its output file exists, so "exit 0, wrote nothing" shows up as a failure. And the summary lists every configured step every day, so a skip is a visible line instead of a missing one. Longer walkthrough: [docs/how-it-works.md](docs/how-it-works.md).

## Make it yours

The brief layout, the scoring rubric, the skip list, the evening verdicts and the starter feeds that ship here are an example from one invented owner. Keep the ticker and the checks, and replace the example with your own: sources picked from links you acted on, a layout cut down to the lines you use, a scoring cut calibrated on two weeks of your own briefs. Text rules go into `## My brief rules` in `notes/priorities.md`; numbers go into `sources.json` and `ticker.json`. Recipes with the exact files and flags: [docs/build-your-own-canon.md](docs/build-your-own-canon.md).

## Configure

| What | Where |
|---|---|
| Steps, times, retries, summary, health rules | `ticker.json` (from `templates/ticker.example.json`), reference in `skills/brief-ticker/references/config.md` |
| Feeds and weights, dedupe numbers | `sources.json` (from `templates/sources.example.json`), feed URL patterns and tuning keys in `skills/signals-digest/references/sources.md` |
| Carry-over numbers | `carryover` section of `ticker.json`, read by `carryover.py --config ticker.json` |
| Goals, open decisions, hard no's, your own brief rules | `notes/priorities.md` (from `templates/priorities.md`) |
| Daily notes | `notes/daily/YYYY-MM-DD.md` (from `templates/daily-note.md`) |
| Telegram | env `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` (see `templates/env.example`) |
| Scheduler | `templates/crontab.example`, `templates/ecosystem.config.js` |

## Honest limits

- The scripts are tested offline on the example data. Live feeds, Telegram delivery and the PM2 and cron templates were not run end to end by the authors on every OS.
- Model steps run through `claude -p` on a schedule. That costs tokens every day, and the command and its flags may change with your Claude Code version.
- No calendar or email integration is bundled. The brief uses whatever connectors your session has and says "not checked" for the rest.
- Dedupe is title similarity, not embeddings. Two very differently titled articles on the same story both get through.
- The scheduler uses local time and cannot wake a sleeping laptop unless you enable that in the OS. Missed steps show as `[MISS]`; they are not run later than their catch-up window.
- No public feed exists for X/Twitter or most paywalled sites. Bring those in as a JSON file source.

## Credits

- Brief structure ("not checked" vs "nothing found", untrusted content is data, a short reply plus a saved file): inspired by the daily-briefing skill in https://github.com/anthropics/knowledge-work-plugins (Apache-2.0).
- Parallel source gathering and "scannable in 30 seconds": inspired by the chief-of-staff skill listed at https://skills.sh/hartreeworks/skill--chief-of-staff/chief-of-staff (ideas only).
- Open-decisions section and flagging repeated deferrals: inspired by https://dev.to/daniel_marin_871e4c78cfc0/i-built-an-ai-chief-of-staff-it-briefs-me-every-morning-and-challenges-my-assumptions-before-i-j3m (ideas only).
- Digest dedupe and Telegram delivery patterns: inspired by https://github.com/black-hak/feedmind (MIT), https://github.com/Pappet/ai_digest and https://github.com/rfrenoy/rss-reader (ideas only, no code copied).
- Repo and skill layout: modelled on https://github.com/anthropics/skills and https://github.com/obra/superpowers (MIT).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Agents working on the repo: [AGENTS.md](AGENTS.md).

<!-- author:start -->
## Author

Built and maintained by [Artem Mavrin](https://github.com/mavrin-xv). This repo is one of a set of agent skill packs for marketing and operations work. Each one installs on its own; the full list is in [agent-skill-packs](https://github.com/mavrin-xv/agent-skill-packs). If a pack saved you an afternoon, a star helps other people find it.
<!-- author:end -->

## License

MIT. See [LICENSE](LICENSE).

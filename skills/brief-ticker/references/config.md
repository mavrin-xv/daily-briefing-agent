# ticker.json reference

Full working example: `templates/ticker.example.json`. Demo that runs offline: `examples/ticker.demo.json`.

## Top level

| Key | Default | Meaning |
|---|---|---|
| `state_dir` | `state` | where `ticker-state.json`, `ticker.log` and `ticker.lock` live, relative to the config file |
| `steps` | required | list of steps, run in order on each tick |
| `summary` | none | the one daily message; omit to run steps without a summary |
| `health` | none | settings for `health_check.py` |
| `carryover` | none | numbers for `carryover.py`, read only when that script gets `--config ticker.json`; the ticker ignores it |

## Step

| Key | Default | Meaning |
|---|---|---|
| `name` | required | unique id; shown in the summary |
| `at` | `00:00` | local time the step becomes due, `HH:MM` |
| `catch_up_hours` | 6 | how long after `at` the step may still run (machine was asleep). After that it is `missed` |
| `max_attempts` | 3 | runs per day before the step is `capped` |
| `timeout_sec` | 900 | kill the command after this |
| `command` | required | argument list, no shell. Use `["bash", "-c", "..."]` if you need pipes |
| `expect` | none | file that proves the step worked. Without it, exit 0 counts as done |
| `enabled` | true | false shows the step as `off` |
| `days` | every day | e.g. `["mon","wed","fri"]` |

Placeholders in `command`, `expect` and `summary.include[].path`:
`{date}` today `YYYY-MM-DD`, `{yesterday}`, `{root}` folder of the config, `{python}` the interpreter running the ticker.

**Always set `expect` for steps that produce a file.** A model step can exit 0 after writing nothing; `expect` turns that into a visible failure.

## Status values

| Status | Shown as | Meaning |
|---|---|---|
| `off` | `[off]` | disabled or not a scheduled weekday |
| `pending` | `[..]` | before `at` |
| `due` | `[..]` | will run on this tick |
| `done` | `[OK]` | `expect` exists (or ran ok without `expect`) |
| `failed` | `[FAIL]` | last attempt failed; will retry next tick while attempts remain |
| `capped` | `[FAIL]` | out of attempts today |
| `missed` | `[MISS]` | window passed and the step never succeeded |

## summary

| Key | Default | Meaning |
|---|---|---|
| `title` | `Daily brief` | first words of the message |
| `at` | `09:00` | earliest time the summary goes out. Put it after the steps it includes |
| `send` | `stdout` | `stdout` or `telegram` |
| `include` | `[]` | files to quote: `{label, path, lines}`. Blank lines are dropped |

The summary is sent once per day. `--resend` sends it again. A delivery failure is logged and the tick exits 1.

## health

| Key | Meaning |
|---|---|
| `daily_files` | `[{label, path, days}]`: alert when `path` (with `{date}`) is missing for any of the last `days` days |
| `freshness` | `[{path, max_age_days, regex}]`: alert when the date in the file body is too old. Default regex matches a line `Updated: YYYY-MM-DD` |
| `ticker_max_age_min` | alert when the last tick is older than this |
| `pm2_process` | PM2 app name to check; skipped when `pm2` is not installed |

## carryover

The script holds the defaults; this section is the slot that overrides them. A flag on the command line (`--threshold`, `--lookback`) wins over the section.

| Key | Default | Meaning |
|---|---|---|
| `threshold` | 3 | open days in a row that force a verdict |
| `lookback` | 14 | days of notes to read |
| `similarity` | 0.6 | word overlap, 0 to 1, at which a reworded task counts as the same task |
| `min_word_chars` | 3 | shorter words are ignored in the match |

## State file

`state/ticker-state.json` keeps 14 days: per day the attempts, status, notes (last 3 output lines), alerts sent and the summary time. It is safe to delete; the ticker starts fresh and treats today's steps as not run.

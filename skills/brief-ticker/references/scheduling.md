# Scheduling the ticker

The ticker decides what is due. The scheduler only wakes it every 30 minutes. That split is the point: one scheduler entry, one place to look when something stops.

## cron (Linux, macOS)

`templates/crontab.example` has the full block. The line:

```
*/30 * * * * cd "$HOME/briefing" && python3 skills/brief-ticker/scripts/ticker.py --config ticker.json >> state/cron.out 2>&1
```

Traps:
- cron has a tiny PATH. If a step calls `claude`, use its full path (`which claude`) in `ticker.json` or set `PATH=` at the top of the crontab.
- cron does not read your shell profile. Put `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` in the crontab or in a file you `source` in the command.
- macOS: cron needs Full Disk Access to read some folders. launchd is the native alternative; the same 30-minute interval works with `StartInterval 1800`.

## PM2 (any OS with Node)

`templates/ecosystem.config.js`:

```
pm2 start templates/ecosystem.config.js
pm2 save
pm2 startup        # once, so PM2 itself starts on boot
```

Traps:
- Use `cron_restart` with `autorestart: false`. With `autorestart: true` a short job restarts in a loop and burns CPU.
- PM2 can show `stopped` between ticks; that is normal for a cron job. The health check looks at the ticker's own last tick time, which is the honest signal.
- After a reboot without `pm2 startup`, nothing runs and nothing complains. The next morning brief shows `ticker last tick N min ago`, if anything else is still alive. That is why the health check also runs from the brief.

## Windows Task Scheduler

```
schtasks /Create /SC MINUTE /MO 30 /TN brief-ticker /TR "python3 C:\briefing\skills\brief-ticker\scripts\ticker.py --config C:\briefing\ticker.json"
```

Traps:
- Tick "Run whether user is logged on or not" if the machine is often locked; then set the env vars as system variables, not user variables.
- "Wake the computer to run this task" is off by default. Without it, a sleeping laptop catches up when it wakes, inside each step's `catch_up_hours`.
- Use `{python}` in step commands so steps run with the same interpreter as the ticker.

## Sleep, travel, time zones

- The ticker uses local time. Travelling across zones shifts every step; set the machine clock or accept the shift.
- Laptop closed overnight: steps whose window passed show `[MISS]` in the summary. Raise `catch_up_hours` for steps that may run late (signals is fine at noon; a morning brief at 15:00 is not useful, so keep that one short).

## Running on a server instead

A small VPS with cron avoids the sleep problem. Copy the project folder, set the env vars, add the cron line. Notes and priorities then need syncing (git, Syncthing or a shared drive); the health check's `freshness` rule tells you when the sync stopped.

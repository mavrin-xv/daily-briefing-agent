# Telegram delivery

`scripts/send_telegram.py` uses the Bot API over HTTPS with the standard library. No package to install.

## Setup

1. In Telegram, open BotFather, send `/newbot`, pick a name. You get a token like `123456:ABC...`.
2. Open a chat with your new bot and send it any message. Bots cannot message you first.
3. Find your chat id: open `https://api.telegram.org/bot<TOKEN>/getUpdates` in a browser and read `"chat":{"id":...}`. For a group, add the bot to the group, post a message, and use the negative id.
4. Export both:
   ```
   export TELEGRAM_BOT_TOKEN="123456:ABC..."
   export TELEGRAM_CHAT_ID="..."
   ```
5. Test: `python3 scripts/send_telegram.py --check`, then `python3 scripts/send_telegram.py "hello"`.

## Keeping the token safe

- Env vars only. Never write the token into `ticker.json`, a skill file or a commit. `.env` and `ticker.json` are in `.gitignore` for that reason.
- If the token leaks, send `/revoke` to BotFather and set the new one.
- The bot only talks to the chat id you set. Anyone else who finds the bot gets no brief.

## Message rules

- One summary per day, plus at most one alert per failing step per day.
- Plain text, no Markdown parse mode: a stray underscore in a feed title would otherwise make Telegram reject the whole message.
- Long messages are split at 4000 characters on line breaks.
- A rejected message (bad token, bot blocked, chat id wrong) is logged in `state/ticker.log` and the tick exits 1. It is never dropped quietly.

## Other channels

To send somewhere else (Slack webhook, email, Discord), write a script with the same contract: read text from an argument or stdin, exit 0 on delivery, print the error and exit 1 otherwise. Then set `"send": "stdout"` and add a final step that pipes the summary to it, or replace `send_telegram.py`'s `send()` function.

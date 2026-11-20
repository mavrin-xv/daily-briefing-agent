#!/usr/bin/env python3
"""Send plain text to a Telegram chat through the Bot API. Stdlib only.

Splits messages longer than 4000 characters on line breaks (Telegram's limit is 4096),
retries once on a network error, never raises.

Usage:
  python3 send_telegram.py "text to send"
  echo "text" | python3 send_telegram.py -
  python3 send_telegram.py --check          # verify token + chat id with getMe, send nothing

Env: TELEGRAM_BOT_TOKEN (from @BotFather), TELEGRAM_CHAT_ID (your user id or a group id).
Exit: 0 sent, 1 failed (reason on stderr).
"""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request

LIMIT = 4000


def chunks(text):
    out, cur = [], ""
    for line in text.splitlines(keepends=True):
        while len(line) > LIMIT:
            out.append(line[:LIMIT]); line = line[LIMIT:]
        if len(cur) + len(line) > LIMIT:
            out.append(cur); cur = ""
        cur += line
    if cur.strip():
        out.append(cur)
    return out or [""]


def _call(token, method, data):
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/{method}",
                                 data=urllib.parse.urlencode(data).encode(), method="POST")
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())


def send(text, token=None, chat_id=None):
    """Return (ok, error_message)."""
    token = token or os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = chat_id or os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        return False, "TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID not set"
    for part in chunks(text):
        for attempt in (1, 2):
            try:
                res = _call(token, "sendMessage", {"chat_id": chat_id, "text": part,
                                                   "disable_web_page_preview": "true"})
                if not res.get("ok"):
                    return False, f"telegram said: {res.get('description')}"
                break
            except (urllib.error.URLError, OSError, ValueError) as e:
                if attempt == 2:
                    return False, f"network: {e}"
                time.sleep(3)
    return True, ""


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__); sys.exit(0)
    if sys.argv[1] == "--check":
        tok = os.environ.get("TELEGRAM_BOT_TOKEN")
        if not tok:
            print("TELEGRAM_BOT_TOKEN not set", file=sys.stderr); sys.exit(1)
        try:
            me = _call(tok, "getMe", {})
            print(f"bot ok: @{me['result']['username']}; chat id set: {bool(os.environ.get('TELEGRAM_CHAT_ID'))}")
            sys.exit(0)
        except Exception as e:  # noqa: BLE001
            print(f"check failed: {e}", file=sys.stderr); sys.exit(1)
    msg = sys.stdin.read() if sys.argv[1] == "-" else " ".join(sys.argv[1:])
    ok, err = send(msg)
    if not ok:
        print(err, file=sys.stderr)
    sys.exit(0 if ok else 1)

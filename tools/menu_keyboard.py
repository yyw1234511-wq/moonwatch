# -*- coding: utf-8 -*-
"""Put a command keyboard (the button panel under the input box) into a Telegram chat or topic.

Telegram's "/" command menu only allows Latin names. This panel can hold any text, so the
buttons can be in the user's language ("#실황", "#live", ...). Tapping a button sends its text.

  python tools/menu_keyboard.py --chat -100123456789 [--topics 12,13] [--buttons buttons.json]
  python tools/menu_keyboard.py --chat -100123456789 --remove

buttons.json: [["#live", "#usage"], ["#restart"]]   (rows of button texts)
The token comes from TELEGRAM_BOT_TOKEN or TELEGRAM_STATE_DIR/.env and is never printed.
In forum groups each topic has its own panel, so pass every topic you want it in (0 = General).
Telegram has no "start collapsed" option: sending the panel opens it once in that topic.
Apache-2.0. Part of moonwatch.
"""
import argparse
import json
import os
import re
import sys
import urllib.request

DEFAULT = [["#live"]]


def token():
    t = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if t:
        return t
    d = os.environ.get("TELEGRAM_STATE_DIR") or os.path.join(os.path.expanduser("~"), ".claude", "channels", "telegram")
    try:
        m = re.search(r"^TELEGRAM_BOT_TOKEN=(.+)$", open(os.path.join(d, ".env"), encoding="utf-8").read(), re.M)
        return m.group(1).strip().strip('"').strip("'") if m else ""
    except OSError:
        return ""


def call(tok, method, body):
    req = urllib.request.Request(f"https://api.telegram.org/bot{tok}/{method}", data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return json.load(e)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chat", required=True)
    ap.add_argument("--topics", default="", help="comma list of forum topic ids, 0 = General")
    ap.add_argument("--buttons", help="json file with rows of button texts")
    ap.add_argument("--text", default="⌨️ Command buttons. Open them with the keyboard icon next to the input box.")
    ap.add_argument("--remove", action="store_true")
    a = ap.parse_args()
    tok = token()
    if not tok:
        sys.exit("no bot token (set TELEGRAM_BOT_TOKEN or TELEGRAM_STATE_DIR)")
    rows = json.load(open(a.buttons, encoding="utf-8")) if a.buttons else DEFAULT
    topics = [int(x) for x in a.topics.split(",") if x.strip()] or [0]
    for t in topics:
        body = {"chat_id": a.chat, "text": a.text}
        if a.remove:
            body["reply_markup"] = {"remove_keyboard": True}
        else:
            body["reply_markup"] = {"keyboard": [[{"text": b} for b in row] for row in rows],
                                    "is_persistent": False, "one_time_keyboard": True, "resize_keyboard": True}
        if t:
            body["message_thread_id"] = t
        r = call(tok, "sendMessage", body)
        print(f"topic {t}: {'ok' if r.get('ok') else r.get('description')}")


if __name__ == "__main__":
    main()

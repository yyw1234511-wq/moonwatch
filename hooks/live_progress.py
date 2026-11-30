# -*- coding: utf-8 -*-
"""Live progress for Claude Code sessions that talk over Telegram.

While the session works on a Telegram message, one message in the chat shows what it is
doing right now (last 6 tool calls in plain words, a moon that fills up, elapsed time and a
⏹ Stop button). When the reply goes out, the live message is removed.

One file, several hook events (the first argument picks the part):
  turn  (UserPromptSubmit)        remember which chat/topic this turn belongs to; "#live" toggles
  tool  (PreToolUse)              send or update the live message; deny the call if ⏹ was tapped
  done  (PostToolUse on reply, Stop)  remove the live message
  tick / think                    started by the hook itself in the background

Settings (environment, or lines in TELEGRAM_STATE_DIR/.env):
  TELEGRAM_LIVE_DIR   folder shared with the patched plugin. default ~/.claude/channels/moonwatch
  TELEGRAM_LIVE_LANG  en | ko. default en
  TELEGRAM_LIVE_STOP_BUTTON  1 | 0. default 1 (needs the patched plugin)
  TELEGRAM_LIVE_DISABLE      set to 1 in child sessions that must stay quiet

Never prints the bot token. Fails silently: a hook must never block the session by crashing.
Apache-2.0. Part of moonwatch.
"""
import io
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

CHANNEL_MARK = 'source="plugin:telegram:telegram"'
TICK = 3.5          # seconds between moon frames. ~17 edits/min keeps one bot under Telegram's per-chat cap
MAX_LINES = 6
DETACHED = 0x00000008 | 0x08000000 | 0x00000200 if os.name == "nt" else 0


# ---------- settings ----------
def state_dir():
    return os.environ.get("TELEGRAM_STATE_DIR") or os.path.join(os.path.expanduser("~"), ".claude", "channels", "telegram")


_env_cache = None


def setting(name, default=""):
    global _env_cache
    if os.environ.get(name):
        return os.environ[name]
    if _env_cache is None:
        _env_cache = {}
        try:
            for line in io.open(os.path.join(state_dir(), ".env"), encoding="utf-8", errors="replace"):
                m = re.match(r"^(\w+)=(.*)$", line.strip())
                if m:
                    _env_cache[m.group(1)] = m.group(2).strip().strip('"').strip("'")
        except Exception:
            pass
    return _env_cache.get(name, default)


def live_dir():
    return setting("TELEGRAM_LIVE_DIR") or os.path.join(os.path.expanduser("~"), ".claude", "channels", "moonwatch")


def lang():
    return "ko" if setting("TELEGRAM_LIVE_LANG", "en").lower().startswith("ko") else "en"


def bot_tag():
    parts = [x for x in state_dir().replace("\\", "/").split("/") if x]
    return re.sub(r"[^A-Za-z0-9_-]", "", parts[-1] if parts else "telegram")


def token():
    return setting("TELEGRAM_BOT_TOKEN").strip()


# ---------- words ----------
WORDS = {
    "en": {"live": "📡 Live", "step": "step {n}/{m}", "done": "done", "stopping": "⏹ stopping", "thinking": "💭 thinking about the answer",
           "sec": "{s}s", "min": "{m}m {s}s", "stop": "⏹ Stop", "on": "on", "off": "off",
           "toggled": "[live hook] #live received: live progress for this bot is now {x}. Do nothing else; reply with one line: \"Live {x}\".",
           "deny": "The user tapped ⏹ Stop on the live message. Stop here. Do not call more tools; reply on Telegram with a short note of what is done and what is not, then end the turn. The user will say whether to continue."},
    "ko": {"live": "📡 실황", "step": "{n}/{m}단계", "done": "끝", "stopping": "⏹ 멈추는 중", "thinking": "💭 답 생각하는 중",
           "sec": "{s}초", "min": "{m}분 {s}초", "stop": "⏹ 멈춤", "on": "켜짐", "off": "꺼짐",
           "toggled": "[실황 훅] #실황 을 받아 이 봇의 실황을 「{x}」으로 바꿨다. 다른 일 하지 말고 「실황 {x}」 한 줄만 답장한다.",
           "deny": "사용자가 실황의 ⏹ 멈춤 단추를 눌렀다. 하던 일을 여기서 멈춘다. 다른 도구를 더 부르지 말고, 지금까지 한 것과 안 한 것을 텔레그램 답장으로 짧게 알린 뒤 턴을 닫는다. 이어서 할지는 사용자가 말한다."},
}


def w(key, **kw):
    return WORDS[lang()][key].format(**kw)


try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from tool_labels import label as tool_label
except Exception:  # keep working even if the label file is missing
    def tool_label(name, args=None, lang="en"):
        return "⚙️ " + str(name)


# ---------- telegram ----------
def backed_off():
    try:
        d = json.load(open(os.path.join(live_dir(), f"backoff_{bot_tag()}.json"), encoding="utf-8"))
        return time.time() * 1000 < float(d.get("until", 0))
    except Exception:
        return False


def api(method, body):
    tok = token()
    if not tok or backed_off():
        return None
    req = urllib.request.Request(f"https://api.telegram.org/bot{tok}/{method}", data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read())
        except Exception:
            return {"ok": False, "error_code": e.code}
    except Exception:
        return None


def log(what, msg_id, r):
    try:
        res = "ok" if (r and r.get("ok")) else ("no-response" if r is None else f"{r.get('error_code')} {str(r.get('description'))[:60]}")
        f = os.path.join(live_dir(), f"log_{bot_tag()}.txt")
        if os.path.exists(f) and os.path.getsize(f) > 200000:
            os.replace(f, f + ".old")
        io.open(f, "a", encoding="utf-8").write(f"{time.strftime('%m-%d %H:%M:%S')} {what} {msg_id} {res}\n")
    except Exception:
        pass


# ---------- state ----------
def is_on():
    return not os.path.exists(os.path.join(live_dir(), f"{bot_tag()}.off"))


def short_sid(sid):
    return re.sub(r"[^A-Za-z0-9-]", "", sid or "x")[:40]


def state_file(sid):
    return os.path.join(live_dir(), f"{bot_tag()}_{short_sid(sid)}.json")


def load(sid):
    try:
        return json.load(open(state_file(sid), encoding="utf-8"))
    except Exception:
        return {}


def save(sid, d):
    os.makedirs(live_dir(), exist_ok=True)
    json.dump(d, open(state_file(sid), "w", encoding="utf-8"), ensure_ascii=False)


class Lock:
    """Tools called in parallel fire this hook in parallel. Without a lock both read "no message yet",
    both send one, and the one that loses the write is never deleted. 15s-old locks are treated as dead."""

    def __init__(self, sid):
        self.f = state_file(sid)[:-5] + ".lock"
        self.held = False

    def __enter__(self):
        os.makedirs(live_dir(), exist_ok=True)
        end = time.time() + 12
        while time.time() < end:
            try:
                os.close(os.open(self.f, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
                self.held = True
                break
            except FileExistsError:
                try:
                    if time.time() - os.path.getmtime(self.f) > 15:
                        os.remove(self.f)
                        continue
                except Exception:
                    pass
                time.sleep(0.1)
            except Exception:
                break
        return self

    def __exit__(self, *a):
        if self.held:
            try:
                os.remove(self.f)
            except Exception:
                pass


def stop_file(sid):
    return state_file(sid)[:-5] + ".stop"


def stop_requested(sid):
    try:
        return time.time() - os.path.getmtime(stop_file(sid)) < 600
    except Exception:
        return False


def clear_stop(sid):
    try:
        os.remove(stop_file(sid))
    except Exception:
        pass


def stop_button(sid):
    if setting("TELEGRAM_LIVE_STOP_BUTTON", "1") == "0" or stop_requested(sid):
        return {}
    if not os.path.exists(os.path.join(live_dir(), f"{bot_tag()}.stopok")):  # written by the patched plugin at start
        return {}
    return {"reply_markup": {"inline_keyboard": [[{"text": w("stop"), "callback_data": "sil:" + short_sid(sid)}]]}}


def elapsed(start):
    s = int(time.time() - start)
    return w("sec", s=s) if s < 60 else w("min", m=s // 60, s=s % 60)


# ---------- drawing ----------
STEP = re.compile(r"^\s*\[(\d{1,2})\s*/\s*(\d{1,2})\]\s*")


def draw(d):
    """Finished lines get a full moon 🌕; the current line's moon fills 🌑🌒🌓🌔 by step [n/m] or by time."""
    lines = d.get("lines") or []
    step = d.get("step")
    if step:
        fill = min(int((step[0] - 1) / max(step[1], 1) * 4), 3)
    else:
        fill = min(int((time.time() - d.get("last", time.time())) / TICK), 3)
    head = w("live") + (" · " + w("step", n=step[0], m=step[1]) if step else "") + f" · {elapsed(d.get('at', time.time()))}"
    if d.get("stopping"):
        head = f"{w('live')} · {w('stopping')} · {elapsed(d.get('at', time.time()))}"
    moon = "🌑🌒🌓🌔"[fill] + " "
    return head + "\n" + "\n".join(("🌕 " + x) if i < len(lines) - 1 else (moon + x) for i, x in enumerate(lines))


# ---------- remove ----------
def remove(sid):
    with Lock(sid):
        d = load(sid)
        left = [m for m in ([d.get("msg")] + list(d.get("sent") or [])) if m]
        if left:
            if d.get("msg") and d.get("lines"):
                # show the last line as a full moon for a moment before deleting, so it reads as "finished"
                save(sid, dict(d, msg=None, sent=left))
                r = api("editMessageText", {"chat_id": d["chat"], "message_id": d["msg"],
                                            "text": f"{w('live')} · {w('done')} · {elapsed(d.get('at', time.time()))}\n"
                                                    + "\n".join("🌕 " + x for x in d["lines"])})
                if r and r.get("ok"):
                    time.sleep(1.2)
            failed = []
            for m in dict.fromkeys(left):
                ok = False
                for _ in range(3):
                    r = api("deleteMessage", {"chat_id": d["chat"], "message_id": m})
                    log("delete", m, r)
                    desc = str((r or {}).get("description", ""))
                    if r and (r.get("ok") or "not found" in desc or "can't be deleted" in desc):
                        ok = True
                        break
                    time.sleep(min(float(((r or {}).get("parameters") or {}).get("retry_after", 1)), 4))
                if not ok:
                    failed.append(m)
            d.update(msg=None, sent=failed, lines=[])   # keep failures and retry next time
            save(sid, d)
        if d.get("chat"):
            d = load(sid)
            d["done"] = time.time()   # a late "thinking" line must not appear after the answer
            save(sid, d)


def clean_dead_sessions(sid):
    """A session killed mid-turn never runs its done hook. Remove live messages of this bot's other
    sessions that have been quiet for 2 minutes."""
    import glob
    prefix = os.path.join(live_dir(), f"{bot_tag()}_")
    for f in glob.glob(prefix + "*.json"):
        other = os.path.basename(f)[len(bot_tag()) + 1:-5]
        if other == short_sid(sid):
            continue
        try:
            d = json.load(open(f, encoding="utf-8"))
            if (d.get("msg") or d.get("sent")) and time.time() - max(d.get("last", 0), d.get("at", 0)) > 120:
                remove(other)
        except Exception:
            pass


def spawn(*args):
    try:
        subprocess.Popen([sys.executable, os.path.abspath(__file__), *args], stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=DETACHED, close_fds=True)
    except Exception:
        pass


# ---------- hook parts ----------
def turn(inp):
    text = str(inp.get("prompt", ""))
    if CHANNEL_MARK not in text:
        return
    sid = inp.get("session_id", "")
    c = re.search(r'chat_id="(-?\d+)"', text)
    t = re.search(r'thread_id="(\d+)"', text)
    if not c:
        return
    prev = load(sid)
    # A message that arrives while the bot is working (live message up, a tool ran in the last 2 min)
    # continues the same live message. Tap ⏹ to stop instead.
    busy = bool(prev.get("msg")) and time.time() - prev.get("last", 0) < 120 and prev.get("chat") == c.group(1)
    if not busy:
        clear_stop(sid)
        clean_dead_sessions(sid)
        remove(sid)
        save(sid, {"chat": c.group(1), "thread": t.group(1) if t else None, "msg": None, "lines": [], "at": time.time(),
                   "sent": load(sid).get("sent") or []})
    body = re.sub(r"<[^>]+>", "", text).strip()
    if body.lower() in ("#live", "#실황"):
        os.makedirs(live_dir(), exist_ok=True)
        f = os.path.join(live_dir(), f"{bot_tag()}.off")
        if os.path.exists(f):
            os.remove(f)
            now = w("on")
        else:
            open(f, "w").write(time.strftime("%Y-%m-%d %H:%M"))
            now = w("off")
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": w("toggled", x=now)}},
                         ensure_ascii=False))
        return
    # Show a line right away even for answers that use no tools. Sending takes ~1-2s, so do it in the background.
    if is_on() and not busy and not body.startswith("#"):
        spawn("think", sid)


def tick_alive(sid):
    try:
        return time.time() - os.path.getmtime(state_file(sid)[:-5] + ".tick") < TICK * 3
    except Exception:
        return False


def start_ticker(sid):
    try:
        open(state_file(sid)[:-5] + ".tick", "w").write(str(time.time()))
    except Exception:
        pass
    spawn("tick", sid)


def tick(sid):
    """Background loop: move the moon every TICK seconds while the live message is up."""
    fails, start, last_text = 0, time.time(), ""
    beat = state_file(sid)[:-5] + ".tick"
    while time.time() - start < 1800:
        time.sleep(TICK)
        try:
            open(beat, "w").write(str(time.time()))
        except Exception:
            pass
        d = load(sid)
        if not d:
            continue
        if not d.get("msg") or not is_on():
            break
        if time.time() - d.get("last", d.get("at", 0)) > 600:
            break
        if backed_off():
            continue
        d["stopping"] = stop_requested(sid)
        text = draw(d)
        if text == last_text:
            continue
        r = api("editMessageText", dict({"chat_id": d["chat"], "message_id": d["msg"], "text": text}, **stop_button(sid)))
        if r and r.get("ok"):
            fails, last_text = 0, text
        else:
            fails += 1
            if fails >= 3:
                break
    try:
        os.remove(beat)
    except Exception:
        pass


def tool(inp):
    name = inp.get("tool_name", "")
    if not is_on() or "telegram" in name:
        return
    sid = inp.get("session_id", "")
    if stop_requested(sid):
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                 "permissionDecisionReason": w("deny")}}, ensure_ascii=False))
        return
    with Lock(sid):
        tool_inner(inp, name, sid)


def tool_inner(inp, name, sid):
    d = load(sid)
    if not d.get("chat") or time.time() - d.get("at", 0) > 3600:
        return
    args = dict(inp.get("tool_input") or {})
    m = STEP.match(str(args.get("description") or ""))
    if m:  # a description that starts with [2/5] drives the step counter
        d["step"] = [int(m.group(1)), int(m.group(2))]
        args["description"] = args["description"][m.end():]
    line = w("thinking") if name == "__think__" else tool_label(name, args, lang())
    d["lines"] = (d.get("lines") or [])[-(MAX_LINES - 1):] + [line]
    d["last"] = time.time()
    alive = tick_alive(sid)
    if d.get("msg"):
        if not alive:  # with a ticker running, the next beat redraws (saves sends)
            api("editMessageText", dict({"chat_id": d["chat"], "message_id": d["msg"], "text": draw(d)}, **stop_button(sid)))
    else:
        body = dict({"chat_id": d["chat"], "text": draw(d), "disable_notification": True}, **stop_button(sid))
        if d.get("thread"):
            body["message_thread_id"] = int(d["thread"])
        r = api("sendMessage", body)
        log("send", (r or {}).get("result", {}).get("message_id") if r and r.get("ok") else "-", r)
        if r and r.get("ok"):
            d["msg"] = r["result"]["message_id"]
            d["sent"] = (d.get("sent") or []) + [d["msg"]]
    save(sid, d)
    if d.get("msg") and not alive:
        start_ticker(sid)


def done(inp):
    remove(inp.get("session_id", ""))


def main():
    if os.environ.get("TELEGRAM_LIVE_DISABLE") == "1":
        return
    if len(sys.argv) > 2 and sys.argv[1] == "think":
        with Lock(sys.argv[2]):
            d = load(sys.argv[2])
            if not d.get("msg") and d.get("done", 0) < d.get("at", 0):
                tool_inner({"tool_input": {}}, "__think__", sys.argv[2])
        return
    if len(sys.argv) > 2 and sys.argv[1] == "tick":
        tick(sys.argv[2])
        return
    try:
        inp = json.load(sys.stdin)
    except Exception:
        return
    {"turn": turn, "tool": tool, "done": done}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda x: None)(inp)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass

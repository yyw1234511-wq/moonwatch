# -*- coding: utf-8 -*-
"""Offline test: fake Telegram API, walk one turn through turn -> tool x3 -> stop -> done."""
import io, json, os, sys, tempfile, contextlib
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "..", "hooks"))
tmp = tempfile.mkdtemp()
os.environ.update(TELEGRAM_STATE_DIR=os.path.join(tmp, "mybot"), TELEGRAM_LIVE_DIR=os.path.join(tmp, "live"),
                  TELEGRAM_BOT_TOKEN="TEST", TELEGRAM_LIVE_LANG=sys.argv[1] if len(sys.argv) > 1 else "en")
import live_progress as L
calls, nid = [], [100]
def fake(method, body):
    calls.append((method, body))
    if method == "sendMessage":
        nid[0] += 1
        return {"ok": True, "result": {"message_id": nid[0]}}
    return {"ok": True}
L.api, L.spawn = fake, lambda *a: None
L.time.sleep = lambda s: None
os.makedirs(os.environ["TELEGRAM_LIVE_DIR"]); open(os.path.join(os.environ["TELEGRAM_LIVE_DIR"], "mybot.stopok"), "w").write("1")
sid = "abc-123"
prompt = '<channel source="plugin:telegram:telegram" chat_id="-100555" thread_id="7" user="u">hi</channel>'
L.turn({"prompt": prompt, "session_id": sid})
for n, a in [("Bash", {"description": "[1/3] List files"}), ("Read", {"file_path": "/x/a.md"}), ("WebSearch", {"query": "moon"})]:
    L.tool({"tool_name": n, "tool_input": a, "session_id": sid})
sends = [b for m, b in calls if m == "sendMessage"]
edits = [b for m, b in calls if m == "editMessageText"]
ok = True
def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what); ok &= cond
check(len(sends) == 1, f"one live message sent ({len(sends)})")
check(sends[0].get("message_thread_id") == 7, "sent into topic 7")
check(sends[0]["reply_markup"]["inline_keyboard"][0][0]["callback_data"] == "sil:abc-123", "stop button attached")
last = L.draw(L.load(sid)); print("   ", last.replace("\n", " | "))
check("1/3" in last and last.count("🌕") == 2, "step shown, finished lines full moon")
open(L.stop_file(sid), "w").write("1")
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    L.tool({"tool_name": "Bash", "tool_input": {"description": "x"}, "session_id": sid})
check('"deny"' in buf.getvalue(), "tool denied after stop tapped")
L.done({"session_id": sid})
dels = [b for m, b in calls if m == "deleteMessage"]
check(len(dels) == 1 and dels[0]["message_id"] == 101, "live message deleted on done")
check(json.dumps(calls).count("TEST") == 0, "token never in request bodies")
L.turn({"prompt": prompt.replace(">hi<", ">#live<"), "session_id": sid})
check(not L.is_on(), "#live toggles off")
print("ALL PASS" if ok else "SOME FAILED"); sys.exit(0 if ok else 1)

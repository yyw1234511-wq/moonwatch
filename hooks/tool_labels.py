# -*- coding: utf-8 -*-
"""Turn a Claude Code tool call into one plain-language line for people who do not read code.

"Bash" becomes "🔧 Run a command · <the description the model wrote>". The model's own
description is shown as is, so ask your sessions (CLAUDE.md) to write tool descriptions in
the user's language. Apache-2.0. Part of moonwatch.
"""
import os
import re

NAMES = {
    #  tool          icon   en                       ko
    "Bash":         ("🔧", "Run a command",          "명령 실행"),
    "PowerShell":   ("🔧", "Run a command",          "명령 실행"),
    "Read":         ("📄", "Read a file",            "파일 읽기"),
    "Write":        ("📝", "Write a file",           "파일 쓰기"),
    "Edit":         ("✏️", "Edit a file",            "파일 고치기"),
    "NotebookEdit": ("✏️", "Edit a notebook",        "노트 고치기"),
    "Grep":         ("🔎", "Search in files",        "파일에서 찾기"),
    "Glob":         ("🔎", "Find files",             "파일 찾기"),
    "WebSearch":    ("🌐", "Search the web",         "인터넷 검색"),
    "WebFetch":     ("🌐", "Read a web page",        "웹페이지 읽기"),
    "Agent":        ("🤖", "Hand off to a helper",   "도우미에게 맡김"),
    "Skill":        ("📚", "Open a skill",           "작업 설명서 펼침"),
    "SendMessage":  ("💬", "Message another session", "다른 세션에 쪽지"),
    "ToolSearch":   ("🧰", "Load a tool",            "도구 꺼내기"),
    "Monitor":      ("⏱️", "Wait and watch",         "기다리며 지켜보기"),
    "TaskStop":     ("⏹️", "Stop a task",            "작업 멈춤"),
    "AskUserQuestion": ("❓", "Ask you",              "질문"),
    "CronCreate":   ("⏰", "Schedule a job",         "예약 걸기"),
}
MCP = {"reply": ("Telegram reply", "텔레그램 답장"), "react": ("Telegram reaction", "텔레그램 반응"),
       "edit_message": ("Edit Telegram message", "텔레그램 고쳐 쓰기"),
       "download_attachment": ("Download attachment", "텔레그램 첨부 받기")}
NO_DESC = {"en": "(no description)", "ko": "(설명 없음)"}
INSIDE = {"en": "in {x}", "ko": "{x} 안에서"}


def _short(s, n=60):
    s = " ".join(str(s or "").split())
    return (s[:n] + "…") if len(s) > n else s


def label(name, args=None, lang="en"):
    args = args or {}
    name = str(name or "")
    k = 2 if lang == "ko" else 1
    if name.startswith("mcp__"):
        tail = name.split("__")[-1]
        return "⚙️ " + (MCP[tail][k - 1] if tail in MCP else tail.replace("_", " "))
    icon, *words = NAMES.get(name, ("⚙️", name, name))
    extra = ""
    if name in ("Bash", "PowerShell", "Monitor"):
        extra = args.get("description") or NO_DESC.get(lang, NO_DESC["en"])
    elif name in ("Read", "Write", "Edit", "NotebookEdit"):
        extra = os.path.basename(str(args.get("file_path") or args.get("notebook_path") or "").replace("\\", "/"))
    elif name in ("Grep", "Glob"):   # regexes mean nothing to most people; show the folder instead
        p = args.get("path") or ""
        if p:
            extra = INSIDE.get(lang, INSIDE["en"]).format(x=os.path.basename(str(p).replace("\\", "/").rstrip("/")))
    elif name == "WebSearch":
        extra = args.get("query") or ""
    elif name == "WebFetch":
        extra = re.sub(r"^https?://(www\.)?", "", args.get("url") or "").split("/")[0]
    elif name == "Agent":
        extra = args.get("description") or ""
    elif name == "Skill":
        extra = args.get("skill") or ""
    elif name == "SendMessage":
        extra = args.get("summary") or args.get("to") or ""
    extra = _short(extra)
    return f"{icon} {words[k - 1]}" + (f" · {extra}" if extra else "")


if __name__ == "__main__":
    for lg in ("en", "ko"):
        for t in [("Bash", {"description": "Find the cheapest flight"}), ("Read", {"file_path": "/a/b/notes.md"}),
                  ("Grep", {"pattern": "x|y", "path": "/repo/src"}), ("WebFetch", {"url": "https://www.example.com/x"}),
                  ("mcp__plugin_telegram_telegram__reply", {})]:
            print(lg, label(*t, lang=lg))

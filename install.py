# -*- coding: utf-8 -*-
"""Install / uninstall moonwatch.

  python install.py              patch the Telegram plugin, copy the hooks, register them in ~/.claude/settings.json
  python install.py --uninstall  put everything back (uses the backups made at install)
  python install.py --dry-run    show what would change, change nothing

What it touches (each one is backed up first, next to the original, as *.before-live):
  ~/.claude/plugins/cache/claude-plugins-official/telegram/<version>/server.ts
  ~/.claude/settings.json   (adds 4 hook entries, nothing else)
and copies hooks/ to ~/.claude/hooks/moonwatch/.

The patch is made for the official plugin's server.ts as of plugin 0.0.7. If your server.ts is a
different version, the installer stops instead of overwriting it; then apply plugin/live.patch
by hand (git apply) or open an issue. Restart your Claude Code sessions afterwards.
Apache-2.0. Part of moonwatch.
"""
import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CLAUDE = Path.home() / ".claude"
SETTINGS = CLAUDE / "settings.json"
HOOK_DIR = CLAUDE / "hooks" / "moonwatch"
KNOWN = {"d902d7195a527b579b889cfdbf251fc24fd224a68e319ac6b7c3b691515c3458": "0.0.7"}
TAG = "moonwatch"


def sha(p):
    return hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def plugin_files():
    root = CLAUDE / "plugins" / "cache" / "claude-plugins-official" / "telegram"
    return sorted(root.glob("*/server.ts")) if root.exists() else []


def hook_entries():
    py = sys.executable.replace("\\", "/")
    script = (HOOK_DIR / "live_progress.py").as_posix()
    cmd = lambda part: {"type": "command", "command": f'"{py}" "{script}" {part}'}
    return {
        "UserPromptSubmit": {"hooks": [cmd("turn")]},
        "PreToolUse": {"hooks": [cmd("tool")]},
        "PostToolUse": {"matcher": "mcp__plugin_telegram_telegram__reply", "hooks": [cmd("done")]},
        "Stop": {"hooks": [cmd("done")]},
    }


def ours(block):
    return any("moonwatch/live_progress.py" in str(h.get("command", "")).replace("\\", "/") for h in block.get("hooks", []))


def install(dry):
    # Read settings.json first: if it is broken, stop before touching the plugin (no half install).
    try:
        s = json.loads(SETTINGS.read_text(encoding="utf-8")) if SETTINGS.exists() else {}
    except (ValueError, OSError) as e:
        sys.exit(f"{SETTINGS} could not be read ({e}). Fix it first; nothing was changed.")
    targets = plugin_files()
    if not targets:
        sys.exit("Telegram plugin not found. Install it first: /plugin install telegram@claude-plugins-official")
    for t in targets:
        h = sha(t)
        if h == sha(HERE / "plugin" / "server.ts"):
            print(f"already patched: {t}")
            continue
        if h not in KNOWN:
            sys.exit(f"unknown server.ts version at {t}\n(sha {h[:12]}). Not overwriting. Apply plugin/live.patch by hand.")
        print(f"patch plugin {KNOWN[h]}: {t}")
        if not dry:
            shutil.copy2(t, t.with_name("server.ts.before-live"))
            shutil.copy2(HERE / "plugin" / "server.ts", t)
    print(f"copy hooks -> {HOOK_DIR}")
    if not dry:
        HOOK_DIR.mkdir(parents=True, exist_ok=True)
        for f in ("live_progress.py", "tool_labels.py"):
            shutil.copy2(HERE / "hooks" / f, HOOK_DIR / f)
    hooks = s.setdefault("hooks", {})
    for ev, block in hook_entries().items():
        arr = hooks.setdefault(ev, [])
        if any(ours(b) for b in arr):
            print(f"hook {ev}: already registered")
            continue
        arr.append(block)
        print(f"hook {ev}: add")
    if not dry:
        if SETTINGS.exists() and not SETTINGS.with_name("settings.json.before-live").exists():
            shutil.copy2(SETTINGS, SETTINGS.with_name("settings.json.before-live"))
        SETTINGS.write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")
    print("done. Restart your Claude Code sessions." if not dry else "(dry run, nothing changed)")


def uninstall(dry):
    for t in plugin_files():
        b = t.with_name("server.ts.before-live")
        if b.exists():
            print(f"restore plugin: {t}")
            if not dry:
                shutil.copy2(b, t)
    if SETTINGS.exists():
        s = json.loads(SETTINGS.read_text(encoding="utf-8"))
        for ev, arr in list((s.get("hooks") or {}).items()):
            keep = [b for b in arr if not ours(b)]
            if len(keep) != len(arr):
                print(f"hook {ev}: remove")
                if keep:
                    s["hooks"][ev] = keep
                else:
                    del s["hooks"][ev]
        if not dry:
            SETTINGS.write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")
    if HOOK_DIR.exists():
        print(f"remove {HOOK_DIR}")
        if not dry:
            shutil.rmtree(HOOK_DIR)
    print("done. Restart your Claude Code sessions." if not dry else "(dry run, nothing changed)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--uninstall", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    (uninstall if a.uninstall else install)(a.dry_run)

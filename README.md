# moonwatch 🌕

**English** · [한국어](README.ko.md) · [中文](README.zh.md) · [日本語](README.ja.md)

See what your Claude Code session is doing from Telegram, stop it with one tap, and answer its questions with buttons.

<img src="docs/preview_en.gif" width="520" alt="A Telegram chat: a live progress message lists the steps the session is taking, then the answer arrives with tap-to-answer buttons">

This is an add-on for the official [Telegram channel plugin](https://github.com/anthropics/claude-plugins-official) for Claude Code. It started as the setup a small team uses to run several Claude Code sessions from one Telegram group, and is shared here in case it helps you too.

## What you get

| | |
|---|---|
| **Live progress** | While the session works, one message shows its last 6 steps in plain words ("Read a file · notes.md"), a moon that fills up 🌑🌒🌓🌔🌕, and the elapsed time. It disappears when the answer arrives. |
| **⏹ Stop button** | Under the live message. Tap it and the session finishes the current step, stops, and tells you what it did and did not do. |
| **Answer buttons** | The session can attach suggested answers to a question. Tap one and it arrives as if you typed it. A "✏️ Write my own" button is always there. |
| **Bold conclusion** | The first line of each reply is sent in bold, so you can read the result at a glance. |
| **Forum topics** | Replies, files and the live message stay in the topic you wrote in. You can give different topics to different sessions. |
| **Reply context** | If you use Telegram's Reply on an earlier message, the session sees which message you meant. |
| **Rate-limit care** | Sends are paced per chat and 429 errors are waited out and retried, so several bots can share one group. |
| **English or Korean** | Buttons and live text in `en` or `ko` (one setting). More languages are welcome. |

## Requirements

- Claude Code with the official Telegram plugin installed and working (`/plugin install telegram@claude-plugins-official`). This add-on is made for plugin version 0.0.7.
- Python 3.9 or newer for the hooks.
- Windows, macOS or Linux.

> **Heads-up for group chats.** The live message shows the commands, file names and paths the bot is using. Everyone in the chat can read it. In a shared group, send `#live` to turn it off for that bot.

## Install

```bash
git clone https://github.com/<you>/moonwatch
cd moonwatch
python install.py --dry-run   # shows what will change
python install.py
```

Then restart your Claude Code sessions. In Telegram, send `#live` to turn the live message off or on for that bot.

The installer backs up every file it changes (`*.before-live`) and `python install.py --uninstall` puts them back. If your plugin's `server.ts` is a different version, the installer stops instead of overwriting it. You can then apply `plugin/live.patch` yourself.

### What the installer changes

1. `~/.claude/plugins/cache/claude-plugins-official/telegram/<version>/server.ts` is replaced with `plugin/server.ts`.
2. `hooks/` is copied to `~/.claude/hooks/moonwatch/`.
3. Four hook entries are added to `~/.claude/settings.json`: `UserPromptSubmit` (turn), `PreToolUse` (tool), `PostToolUse` on the Telegram reply tool (done) and `Stop` (done).

Note: a plugin update replaces `server.ts`. Run `python install.py` again after updating.

## Settings

Put these in the environment or in the bot's `.env` (`~/.claude/channels/telegram/.env`, next to the token).

Save `.env` with LF line endings. The plugin skips lines that end in CRLF (Windows Notepad's default), so the token would not be found.

| Name | Default | Meaning |
|---|---|---|
| `TELEGRAM_LIVE_LANG` | `en` | `en` or `ko`, for buttons and live text |
| `TELEGRAM_LIVE_DIR` | `~/.claude/channels/moonwatch` | Folder shared by the plugin and the hook (stop flags, state) |
| `TELEGRAM_BOLD_FIRST` | `bold` | `bold`, `bold_underline` or `off` |
| `TELEGRAM_FLOOD_PER_MIN` | `14` | Max messages per chat per minute (Telegram's group limit is about 20) |
| `TELEGRAM_THREADS` | | Only handle these topic ids, e.g. `22,12` (`0` is General) |
| `TELEGRAM_THREADS_NOT` | | Handle every topic except these |
| `TELEGRAM_LIVE_STOP_BUTTON` | `1` | `0` hides the ⏹ button |
| `TELEGRAM_LIVE_DISABLE` | | `1` turns the hook off, e.g. for background sessions |

### Steps in the live message

If a tool description starts with `[2/5]`, the live message shows "step 2/5" and the moon fills by step. You can ask for this in your `CLAUDE.md`:

```markdown
For multi-step work, start each Bash description with [current/total], e.g. "[2/5] Download the data".
Write tool descriptions in plain words, in the user's language.
```

### Several sessions, one group

Telegram delivers a bot's messages to one receiver only, so run one bot per session. Give each its own `TELEGRAM_STATE_DIR` (with its token) and split the topics with `TELEGRAM_THREADS`. The pacing keeps the bots under the group's shared limit.

### Command buttons

`tools/menu_keyboard.py` puts a button panel under the input box. Unlike the "/" menu, the buttons can be in any language:

```bash
python tools/menu_keyboard.py --chat -100123456789 --topics 0,12 --buttons my_buttons.json
```

## How it works

- `hooks/live_progress.py` runs on four Claude Code hook events. On the first tool call of a Telegram turn it sends the live message; later calls edit it, and a small background process moves the moon every 3.5 seconds. When the reply tool runs, or the turn ends, the message is deleted.
- The ⏹ button is handled by the patched plugin, which writes a flag file. Before the next tool call the hook sees the flag and denies the call with a message telling the session to stop and report.
- The answer buttons are added by the patched `reply` tool (`choices` parameter). A tap is passed to the session like a typed message.
- The bot token is read from the same `.env` as the plugin and is never logged.

## Similar projects

Other people have built Telegram bridges and progress displays for Claude Code, for example [claude-telegram-supercharged](https://github.com/k1p1l0/claude-telegram-supercharged), [telegram-claude-bridge](https://github.com/suhocki/telegram-claude-bridge) and [claude-over-telegram](https://github.com/debuti/claude-over-telegram). Have a look and pick what fits you. This one stays close to the official plugin and adds the stop button, answer buttons and the step display.

## License

Apache-2.0. `plugin/server.ts` is a modified version of Anthropic's official Telegram plugin, which is also Apache-2.0; see [NOTICE](NOTICE) for what changed. Not affiliated with Anthropic or Telegram.

# moonwatch 🌕

[English](README.md) · [한국어](README.ko.md) · **中文** · [日本語](README.ja.md)

在 Telegram 里看到 Claude Code 会话正在做什么，一键让它停下，用按钮回答它的问题。

<img src="docs/preview_en.gif" width="520" alt="Telegram 对话：实时进度消息逐行列出会话的步骤，完成后回答附带可点击的选项按钮">

这是 Claude Code 官方 [Telegram 频道插件](https://github.com/anthropics/claude-plugins-official) 的扩展。它来自一个小团队在同一个 Telegram 群里运行多个 Claude Code 会话的配置，分享出来，希望对你也有用。

## 功能

| | |
|---|---|
| **实时进度** | 会话工作时，一条消息用通俗的话显示最近 6 个步骤（"Read a file · notes.md"），月亮 🌑🌒🌓🌔🌕 逐渐变圆，并显示已用时间。回答发出后这条消息自动删除。 |
| **⏹ 停止按钮** | 在实时消息下方。点一下，会话做完当前这一步就停下，并告诉你做了什么、还没做什么。 |
| **回答按钮** | 会话提问时可以附上建议答案。点一下就像你亲手输入一样发送。始终附带"✏️ Write my own"按钮。 |
| **首行加粗** | 每条回复的第一行（结论）加粗，一眼就能看到结果。 |
| **话题（Topic）** | 回复、文件和实时消息都留在你发言的话题里。不同话题可以交给不同会话。 |
| **回复上下文** | 用 Telegram 的"回复"引用之前的消息时，会话知道你指的是哪一条。 |
| **限速保护** | 按聊天控制发送频率，遇到 429 会等待后重试，多个机器人可以共用一个群。 |
| **英语或韩语** | 按钮和实时文字可选 `en` 或 `ko`（一个设置）。欢迎贡献更多语言。 |

## 环境要求

- 已安装并正常运行官方 Telegram 插件的 Claude Code（`/plugin install telegram@claude-plugins-official`）。本扩展针对插件 0.0.7 版本。
- Python 3.9 或更高版本（用于钩子）。
- Windows、macOS 或 Linux。

> **在群聊中使用时请注意。** 实况消息会显示机器人正在使用的命令、文件名和路径，群里的每个人都能看到。在多人群聊中，发送 `#live` 即可关闭该机器人的实况。

## 安装

```bash
git clone https://github.com/<you>/moonwatch
cd moonwatch
python install.py --dry-run   # 只显示将要改动的内容
python install.py
```

然后重启 Claude Code 会话。在 Telegram 里发送 `#live` 可以为该机器人开关实时消息。

安装程序会为每个改动的文件留下备份（`*.before-live`），`python install.py --uninstall` 可以全部还原。如果插件的 `server.ts` 版本不同，安装程序会停下而不会覆盖，这时可以手动应用 `plugin/live.patch`。

### 安装程序会改动什么

1. 用 `plugin/server.ts` 替换 `~/.claude/plugins/cache/claude-plugins-official/telegram/<版本>/server.ts`。
2. 把 `hooks/` 复制到 `~/.claude/hooks/moonwatch/`。
3. 在 `~/.claude/settings.json` 中添加四个钩子：`UserPromptSubmit`（turn）、`PreToolUse`（tool）、Telegram 回复工具的 `PostToolUse`（done）和 `Stop`（done）。

注意：插件更新会替换 `server.ts`，更新后请再运行一次 `python install.py`。

## 设置

写在环境变量里，或写在机器人的 `.env`（`~/.claude/channels/telegram/.env`，与 token 放在一起）。

`.env` 请用 LF 换行保存。插件读不了以 CRLF（Windows 记事本默认）结尾的行，会找不到 token。

| 名称 | 默认值 | 含义 |
|---|---|---|
| `TELEGRAM_LIVE_LANG` | `en` | 按钮和实时文字的语言，`en` 或 `ko` |
| `TELEGRAM_LIVE_DIR` | `~/.claude/channels/moonwatch` | 插件和钩子共用的文件夹（停止标记、状态） |
| `TELEGRAM_BOLD_FIRST` | `bold` | `bold`、`bold_underline` 或 `off` |
| `TELEGRAM_FLOOD_PER_MIN` | `14` | 每个聊天每分钟最多发送条数（Telegram 群组上限约 20） |
| `TELEGRAM_THREADS` | | 只处理这些话题 ID，例如 `22,12`（`0` 为 General） |
| `TELEGRAM_THREADS_NOT` | | 处理除这些以外的所有话题 |
| `TELEGRAM_LIVE_STOP_BUTTON` | `1` | `0` 隐藏 ⏹ 按钮 |
| `TELEGRAM_LIVE_DISABLE` | | `1` 关闭钩子，例如用于后台会话 |

### 在实时消息中显示步骤

如果工具描述以 `[2/5]` 开头，实时消息会显示"step 2/5"，月亮也按步骤变圆。可以在 `CLAUDE.md` 中这样要求：

```markdown
For multi-step work, start each Bash description with [current/total], e.g. "[2/5] Download the data".
Write tool descriptions in plain words, in the user's language.
```

### 一个群，多个会话

Telegram 只会把一个机器人的消息交给一个接收者，所以每个会话用一个机器人。为每个会话设置各自的 `TELEGRAM_STATE_DIR`（含该机器人的 token），再用 `TELEGRAM_THREADS` 分配话题。限速会让所有机器人一起守住群组的共同上限。

### 命令按钮面板

`tools/menu_keyboard.py` 会在输入框下方放一个按钮面板。和 "/" 菜单不同，按钮文字可以用任何语言：

```bash
python tools/menu_keyboard.py --chat -100123456789 --topics 0,12 --buttons my_buttons.json
```

## 工作原理

- `hooks/live_progress.py` 在四个 Claude Code 钩子事件上运行。Telegram 回合中第一次调用工具时发送实时消息，之后的调用改写这条消息，一个小的后台进程每 3.5 秒让月亮动一下。回复工具运行或回合结束时删除这条消息。
- ⏹ 按钮由打过补丁的插件处理，它会写一个标记文件。钩子在下一次工具调用前看到标记，就拒绝这次调用，并让会话停下来汇报。
- 回答按钮由打过补丁的 `reply` 工具的 `choices` 参数添加。点击后会像输入的消息一样传给会话。
- 机器人 token 从插件使用的同一个 `.env` 读取，从不写入日志。

## 类似项目

也有其他人为 Claude Code 做了 Telegram 连接和进度显示，例如 [claude-telegram-supercharged](https://github.com/k1p1l0/claude-telegram-supercharged)、[telegram-claude-bridge](https://github.com/suhocki/telegram-claude-bridge) 和 [claude-over-telegram](https://github.com/debuti/claude-over-telegram)。可以都看看，选适合你的。本项目尽量贴近官方插件，增加了停止按钮、回答按钮和步骤显示。

## 许可证

Apache-2.0。`plugin/server.ts` 是 Anthropic 官方 Telegram 插件（同为 Apache-2.0）的修改版，改动见 [NOTICE](NOTICE)。本项目与 Anthropic 和 Telegram 无关。

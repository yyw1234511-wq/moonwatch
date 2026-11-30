# moonwatch 🌕

[English](README.md) · [한국어](README.ko.md) · [中文](README.zh.md) · **日本語**

Claude Code のセッションがいま何をしているかを Telegram で見て、ワンタップで止め、質問にはボタンで答えられます。

<img src="docs/preview_en.gif" width="520" alt="Telegram の会話：ライブ進捗メッセージにセッションの手順が一行ずつ表示され、終わると回答とタップで返せるボタンが届く">

Claude Code 公式の [Telegram チャンネルプラグイン](https://github.com/anthropics/claude-plugins-official) に追加して使う拡張です。ひとつの Telegram グループで複数の Claude Code セッションを動かしている小さなチームの設定を、役に立てばと思い公開しています。

## できること

| | |
|---|---|
| **ライブ進捗** | セッションが作業している間、ひとつのメッセージに直近 6 ステップがわかりやすい言葉で表示されます（"Read a file · notes.md"）。月が 🌑🌒🌓🌔🌕 と満ちていき、経過時間も出ます。回答が届くと消えます。 |
| **⏹ 停止ボタン** | ライブメッセージの下にあります。押すと今のステップまでで止まり、やったことと残ったことを報告します。 |
| **回答ボタン** | セッションが質問するとき、候補の答えをボタンで付けられます。押すと自分で入力したのと同じように送られます。「✏️ Write my own」ボタンが常に付きます。 |
| **1 行目を太字に** | 返信の 1 行目（結論）を太字で送るので、結果がひと目でわかります。 |
| **トピック** | 返信・ファイル・ライブメッセージは話しかけたトピックに出ます。トピックごとに別のセッションへ任せることもできます。 |
| **返信の文脈** | Telegram の「返信」で以前のメッセージを指すと、セッションはどのメッセージのことかわかります。 |
| **送信レートの調整** | チャットごとに送信ペースを抑え、429 が返れば待ってから再送するので、複数のボットでひとつのグループを共有できます。 |
| **英語か韓国語** | ボタンとライブ表示は `en` か `ko` を選べます（設定ひとつ）。他の言語も歓迎です。 |

## 必要なもの

- 公式 Telegram プラグインが入って動いている Claude Code（`/plugin install telegram@claude-plugins-official`）。プラグイン 0.0.7 向けに作っています。
- フック用の Python 3.9 以上
- Windows・macOS・Linux

> **グループチャットで使うとき。** 実況メッセージにはボットが使っているコマンド、ファイル名、パスがそのまま表示され、グループの全員が読めます。共有のグループでは `#live` を送ってそのボットの実況をオフにしてください。

## インストール

```bash
git clone https://github.com/<you>/moonwatch
cd moonwatch
python install.py --dry-run   # 何が変わるかを表示するだけ
python install.py
```

そのあと Claude Code のセッションを再起動します。Telegram で `#live` を送ると、そのボットのライブ表示をオン・オフできます。

インストーラーは変更するファイルごとにバックアップ（`*.before-live`）を残し、`python install.py --uninstall` で元に戻します。プラグインの `server.ts` のバージョンが違うときは上書きせずに止まります。その場合は `plugin/live.patch` を手で当ててください。

### インストーラーが変更するもの

1. `~/.claude/plugins/cache/claude-plugins-official/telegram/<バージョン>/server.ts` を `plugin/server.ts` に置き換えます。
2. `hooks/` を `~/.claude/hooks/moonwatch/` にコピーします。
3. `~/.claude/settings.json` にフックを 4 つ追加します：`UserPromptSubmit`（turn）、`PreToolUse`（tool）、Telegram 返信ツールの `PostToolUse`（done）、`Stop`（done）。

注意：プラグインを更新すると `server.ts` が置き換わります。更新後はもう一度 `python install.py` を実行してください。

## 設定

環境変数か、ボットの `.env`（`~/.claude/channels/telegram/.env`、トークンと同じ場所）に書きます。

`.env` は改行を LF で保存してください。CRLF（Windows メモ帳の既定）だとプラグインがその行を読めず、トークンが見つかりません。

| 名前 | 既定値 | 意味 |
|---|---|---|
| `TELEGRAM_LIVE_LANG` | `en` | ボタンとライブ表示の言語。`en` か `ko` |
| `TELEGRAM_LIVE_DIR` | `~/.claude/channels/moonwatch` | プラグインとフックが共有するフォルダ（停止フラグ、状態） |
| `TELEGRAM_BOLD_FIRST` | `bold` | `bold`、`bold_underline`、`off` |
| `TELEGRAM_FLOOD_PER_MIN` | `14` | チャットごとの 1 分あたり最大送信数（Telegram のグループ上限は約 20） |
| `TELEGRAM_THREADS` | | このトピック ID だけを扱う。例：`22,12`（`0` は General） |
| `TELEGRAM_THREADS_NOT` | | これ以外のトピックをすべて扱う |
| `TELEGRAM_LIVE_STOP_BUTTON` | `1` | `0` で ⏹ ボタンを隠す |
| `TELEGRAM_LIVE_DISABLE` | | `1` でフックを止める。バックグラウンドのセッション用 |

### ライブ表示にステップを出す

ツールの説明が `[2/5]` で始まると、ライブ表示に「step 2/5」が出て、月もステップに合わせて満ちます。`CLAUDE.md` にこう書いておけます：

```markdown
For multi-step work, start each Bash description with [current/total], e.g. "[2/5] Download the data".
Write tool descriptions in plain words, in the user's language.
```

### ひとつのグループに複数のセッション

Telegram はひとつのボットのメッセージをひとつの受け手にしか渡さないので、セッションごとにボットをひとつ用意します。それぞれに `TELEGRAM_STATE_DIR`（そのボットのトークンを置いたフォルダ）を設定し、`TELEGRAM_THREADS` でトピックを分けます。送信ペースの調整で、グループ共通の上限を全員で守れます。

### コマンドボタン

`tools/menu_keyboard.py` は入力欄の下にボタンパネルを置きます。「/」メニューと違い、ボタンの文字はどの言語でも使えます：

```bash
python tools/menu_keyboard.py --chat -100123456789 --topics 0,12 --buttons my_buttons.json
```

## 仕組み

- `hooks/live_progress.py` は Claude Code の 4 つのフックで動きます。Telegram のターンで最初にツールを呼ぶときにライブメッセージを送り、以降の呼び出しではそれを書き換えます。小さなバックグラウンド処理が 3.5 秒ごとに月を動かします。返信ツールが動くかターンが終わるとメッセージを削除します。
- ⏹ ボタンはパッチを当てたプラグインが受け取り、フラグファイルを書きます。フックは次のツール呼び出しの直前にそれを見て、その呼び出しを拒否し、止まって報告するよう伝えます。
- 回答ボタンはパッチを当てた `reply` ツールの `choices` パラメーターで付きます。押すと入力したメッセージと同じようにセッションへ届きます。
- ボットのトークンはプラグインと同じ `.env` から読み、どこにも記録しません。

## 似たプロジェクト

Claude Code 用の Telegram 連携や進捗表示は他の方も作っています。たとえば [claude-telegram-supercharged](https://github.com/k1p1l0/claude-telegram-supercharged)、[telegram-claude-bridge](https://github.com/suhocki/telegram-claude-bridge)、[claude-over-telegram](https://github.com/debuti/claude-over-telegram)。見比べて合うものを選んでください。このプロジェクトは公式プラグインに近い形のまま、停止ボタン・回答ボタン・ステップ表示を加えたものです。

## ライセンス

Apache-2.0。`plugin/server.ts` は Anthropic 公式 Telegram プラグイン（同じく Apache-2.0）の改変版で、変更点は [NOTICE](NOTICE) にあります。Anthropic および Telegram とは関係ありません。

# moonwatch 🌕

[English](README.md) · **한국어** · [中文](README.zh.md) · [日本語](README.ja.md)

클로드 코드 세션이 지금 뭘 하는지 텔레그램에서 보고, 버튼 한 번으로 멈추고, 질문엔 버튼으로 답해요.

<img src="docs/preview_ko.gif" width="520" alt="텔레그램 대화: 실황 메시지에 세션이 하는 일이 한 줄씩 뜨고, 끝나면 답과 함께 누르면 답이 가는 버튼이 붙는다">

클로드 코드 공식 [텔레그램 채널 플러그인](https://github.com/anthropics/claude-plugins-official)에 얹어 쓰는 추가 기능이에요. 텔레그램 그룹 하나에서 클로드 코드 세션 여럿을 돌리던 작은 팀의 설정을 정리해 공개해요.

## 무엇이 되나

| | |
|---|---|
| **실황** | 세션이 일하는 동안 메시지 하나에 최근 6단계가 쉬운 말로 떠요(「파일 읽기 · notes.md」). 달이 🌑🌒🌓🌔🌕 차오르고 걸린 시간도 보여요. 답이 오면 사라져요. |
| **⏹ 멈춤 단추** | 실황 메시지 아래에 있어요. 누르면 지금 하던 단계까지만 하고 멈춘 뒤, 한 것과 안 한 것을 알려 줘요. |
| **답 버튼** | 세션이 질문할 때 추천 답을 버튼으로 붙일 수 있어요. 누르면 직접 친 것처럼 가요. 「✏️ 직접 쓸게요」 버튼은 늘 붙어요. |
| **첫 줄 굵게** | 답의 첫 줄(결론)을 굵게 보내서 한눈에 보여요. |
| **토픽(주제방)** | 답·파일·실황이 말을 건 토픽에 그대로 떠요. 토픽마다 다른 세션에 맡길 수도 있어요. |
| **답장 맥락** | 텔레그램 「답장」으로 예전 메시지를 집어 말하면 세션이 어느 메시지인지 알아요. |
| **보내기 속도 조절** | 방마다 보내는 속도를 맞추고 429(너무 많이 보냄)가 오면 기다렸다 다시 보내서, 봇 여럿이 한 그룹을 같이 써도 막히지 않아요. |
| **영어·한국어** | 버튼과 실황 글을 `en`/`ko` 중에 골라요(설정 한 줄). |

## 필요한 것

- 공식 텔레그램 플러그인이 깔려 돌아가는 클로드 코드(`/plugin install telegram@claude-plugins-official`). 플러그인 0.0.7 판에 맞춰 만들었어요.
- 훅을 돌릴 파이썬 3.9 이상
- 윈도우·맥·리눅스

> **단톡방에서 쓸 때.** 실황 메시지에는 봇이 쓰는 명령, 파일 이름, 경로가 그대로 뜹니다. 방에 있는 모두가 볼 수 있어요. 여럿이 있는 방이라면 `#live`(또는 `#실황`)를 보내 그 봇의 실황을 끄세요.

## 설치

```bash
git clone https://github.com/<you>/moonwatch
cd moonwatch
python install.py --dry-run   # 무엇이 바뀌는지만 보여 줘요
python install.py
```

그다음 클로드 코드 세션을 다시 켜요. 텔레그램에서 `#실황`(또는 `#live`)을 보내면 그 봇의 실황을 끄고 켤 수 있어요.

설치기는 바꾸는 파일마다 백업(`*.before-live`)을 남기고, `python install.py --uninstall` 로 되돌려요. 플러그인 `server.ts` 판이 다르면 덮어쓰지 않고 멈춰요. 그때는 `plugin/live.patch` 를 직접 적용하면 돼요.

### 설치기가 바꾸는 것

1. `~/.claude/plugins/cache/claude-plugins-official/telegram/<판>/server.ts` 를 `plugin/server.ts` 로 바꿔요.
2. `hooks/` 를 `~/.claude/hooks/moonwatch/` 로 복사해요.
3. `~/.claude/settings.json` 에 훅 네 줄을 더해요: `UserPromptSubmit`(turn), `PreToolUse`(tool), 텔레그램 답장 도구의 `PostToolUse`(done), `Stop`(done).

플러그인을 업데이트하면 `server.ts` 가 바뀌어요. 업데이트 뒤엔 `python install.py` 를 한 번 더 돌려요.

## 설정

환경변수나 봇의 `.env`(`~/.claude/channels/telegram/.env`, 토큰 옆)에 적어요.

`.env` 는 줄바꿈을 LF 로 저장해요. 윈도우 메모장 기본값(CRLF)이면 플러그인이 그 줄을 못 읽어서 토큰도 못 찾아요.

| 이름 | 기본값 | 뜻 |
|---|---|---|
| `TELEGRAM_LIVE_LANG` | `en` | 버튼·실황 글 언어. `en` 또는 `ko` |
| `TELEGRAM_LIVE_DIR` | `~/.claude/channels/moonwatch` | 플러그인과 훅이 같이 쓰는 폴더(멈춤 표시, 상태) |
| `TELEGRAM_BOLD_FIRST` | `bold` | `bold`, `bold_underline`(굵게+밑줄), `off` |
| `TELEGRAM_FLOOD_PER_MIN` | `14` | 방 하나에 1분 동안 보낼 최대 수(텔레그램 그룹 한도는 20쯤) |
| `TELEGRAM_THREADS` | | 이 토픽만 받기. 예: `22,12` (`0` 은 General) |
| `TELEGRAM_THREADS_NOT` | | 이 토픽만 빼고 다 받기 |
| `TELEGRAM_LIVE_STOP_BUTTON` | `1` | `0` 이면 ⏹ 단추를 숨겨요 |
| `TELEGRAM_LIVE_DISABLE` | | `1` 이면 훅이 꺼져요. 뒤에서 도는 세션용 |

### 실황에 단계 띄우기

도구 설명이 `[2/5]` 로 시작하면 실황에 「2/5단계」가 뜨고 달도 단계만큼 차요. `CLAUDE.md` 에 이렇게 적어 두면 돼요.

```markdown
여러 단계 일이면 Bash 설명 맨 앞에 [지금/전체]를 붙인다. 예: "[2/5] 자료 받기"
도구 설명은 사용자가 읽는 쉬운 말로 쓴다.
```

### 그룹 하나에 세션 여럿

텔레그램은 봇 하나의 메시지를 한 곳에만 넘겨줘서, 세션마다 봇을 하나씩 둬요. 세션마다 `TELEGRAM_STATE_DIR`(그 봇 토큰이 든 폴더)를 따로 주고 `TELEGRAM_THREADS` 로 토픽을 나눠요. 보내기 속도 조절이 그룹 한도를 같이 지켜요.

### 명령 버튼판

`tools/menu_keyboard.py` 는 입력칸 아래에 버튼판을 올려요. 「/」 메뉴와 달리 버튼 글자를 한글로 쓸 수 있어요.

```bash
python tools/menu_keyboard.py --chat -100123456789 --topics 0,12 --buttons 내_버튼.json
```

## 어떻게 도나

- `hooks/live_progress.py` 가 클로드 코드 훅 네 군데에서 돌아요. 텔레그램 턴에서 첫 도구를 부를 때 실황 메시지를 보내고, 다음 도구부터는 고쳐 써요. 뒤에서 작은 프로그램이 3.5초마다 달을 돌려요. 답장 도구가 돌거나 턴이 끝나면 지워요.
- ⏹ 단추는 고친 플러그인이 받아서 표시 파일을 남겨요. 훅이 다음 도구 직전에 그걸 보고 「멈추고 보고하라」며 그 도구를 막아요.
- 답 버튼은 고친 `reply` 도구의 `choices` 칸으로 붙여요. 누르면 친 글처럼 세션에 가요.
- 봇 토큰은 플러그인과 같은 `.env` 에서 읽고, 어디에도 적지 않아요.

## 비슷한 프로젝트

클로드 코드용 텔레그램 연결이나 진행 표시는 다른 분들도 만들었어요. [claude-telegram-supercharged](https://github.com/k1p1l0/claude-telegram-supercharged), [telegram-claude-bridge](https://github.com/suhocki/telegram-claude-bridge), [claude-over-telegram](https://github.com/debuti/claude-over-telegram) 도 같이 보고 맞는 걸 고르세요. 이건 공식 플러그인에 가깝게 두고 멈춤 단추·답 버튼·단계 표시를 더한 쪽이에요.

## 라이선스

Apache-2.0. `plugin/server.ts` 는 Anthropic 공식 텔레그램 플러그인(역시 Apache-2.0)을 고친 판이고, 고친 곳은 [NOTICE](NOTICE)에 있어요. Anthropic·텔레그램과는 관계없는 개인 프로젝트예요.

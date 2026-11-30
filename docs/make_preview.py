# -*- coding: utf-8 -*-
"""Draw docs/preview_<lang>.gif: a mock Telegram chat showing the live message, then the reply with buttons.
Needs Pillow and the Segoe UI Emoji / Segoe UI (or Malgun Gothic for ko) fonts on Windows.
  python docs/make_preview.py en|ko
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

lang = sys.argv[1] if len(sys.argv) > 1 else "en"
F = "C:/Windows/Fonts/"
txt = ImageFont.truetype(F + ("malgun.ttf" if lang == "ko" else "segoeui.ttf"), 26)
bold = ImageFont.truetype(F + ("malgunbd.ttf" if lang == "ko" else "segoeuib.ttf"), 26)
emo = ImageFont.truetype(F + "seguiemj.ttf", 24)
W, H = 760, 430
BG, BUB_ME, BUB_BOT, INK, SUB, BTN = (14, 22, 33), (43, 82, 120), (24, 37, 51), (235, 240, 245), (130, 150, 170), (36, 52, 70)

S = {
    "en": {"me": "Find me the cheapest flight to Tokyo next Friday", "head": "📡 Live", "step": "step {n}/3",
           "lines": ["🔧 Run a command · Search flight sites", "🌐 Read a web page · skyscanner.com", "📝 Write a file · tokyo_flights.md"],
           "stop": "⏹ Stop", "ans1": "Cheapest: $214 on Peach, Fri 07:10.", "ans2": "Table of 6 options attached.",
           "c": ["Book the 07:10", "Show later flights"], "own": "✏️ Write my own", "sec": "{s}s"},
    "ko": {"me": "다음 주 금요일 도쿄 제일 싼 비행기 찾아줘", "head": "📡 실황", "step": "{n}/3단계",
           "lines": ["🔧 명령 실행 · 항공권 사이트 검색", "🌐 웹페이지 읽기 · skyscanner.co.kr", "📝 파일 쓰기 · 도쿄_항공권.md"],
           "stop": "⏹ 멈춤", "ans1": "제일 싼 건 피치 금요일 07:10, 31만 2천 원이에요.", "ans2": "후보 6개 표를 붙였어요.",
           "c": ["07:10 예약해", "더 늦은 시간 보여줘"], "own": "✏️ 직접 쓸게요", "sec": "{s}초"},
}[lang]


def line(d, x, y, s, font=None, fill=INK):
    """Draw text where emoji use the emoji font."""
    font = font or txt
    for ch in s:
        if ch == '️':
            continue
        f = emo if ord(ch) > 0x2000 and ch not in "₩·…" and not ("\uac00" <= ch <= "\ud7a3") else font
        d.text((x, y + (2 if f is emo else 0)), ch, font=f, fill=fill, embedded_color=True)
        x += d.textlength(ch, font=f)
    return x


def bubble(d, x, y, w, h, color):
    d.rounded_rectangle([x, y, x + w, y + h], 18, fill=color)


def frame(n_lines, fill, secs, done=False, answer=False):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    tw = d.textlength(S["me"], font=txt) + 40
    bubble(d, W - tw - 20, 20, tw, 56, BUB_ME)
    line(d, W - tw, 32, S["me"])
    if answer:
        bubble(d, 20, 100, 640, 110, BUB_BOT)
        line(d, 40, 114, S["ans1"], bold)
        line(d, 40, 160, S["ans2"])
        y = 222
        for c in S["c"] + [S["own"]]:
            d.rounded_rectangle([20, y, 660, y + 48], 12, fill=BTN)
            cw = d.textlength(c, font=txt)
            line(d, 340 - cw / 2, y + 8, c)
            y += 56
        return im
    h = 70 + 44 * max(n_lines, 1)
    bubble(d, 20, 100, 640, h, BUB_BOT)
    head = S["head"] + " · " + (S["step"].format(n=n_lines) if n_lines else "") + " · " + S["sec"].format(s=secs)
    line(d, 40, 112, head, bold if done else txt, SUB)
    for i in range(n_lines):
        moon = "🌕" if (i < n_lines - 1 or done) else "🌑🌒🌓🌔"[fill]
        line(d, 40, 156 + 44 * i, moon + " " + S["lines"][i])
    if not done:
        d.rounded_rectangle([20, 108 + h, 660, 156 + h], 12, fill=BTN)
        sw = d.textlength(S["stop"], font=txt)
        line(d, 340 - sw / 2, 116 + h, S["stop"])
    return im


frames, secs = [], 1
for n in (1, 2, 3):
    for f in range(4):
        frames.append(frame(n, f, secs))
        secs += 1
frames.append(frame(3, 3, secs, done=True))
frames += [frame(0, 0, 0, answer=True)] * 4
out = Path(__file__).with_name(f"preview_{lang}.gif")
frames[0].save(out, save_all=True, append_images=frames[1:], duration=[600] * 12 + [900] + [1200] * 4, loop=0, optimize=True)
print(out, out.stat().st_size // 1024, "KB")

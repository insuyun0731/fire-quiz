# -*- coding: utf-8 -*-
"""PWA 아이콘 생성 — 소방(불꽃) + 공부(펼친 책) 심볼.

index.html/fx.css 의 색을 따른다: 배경 #0F172A, 불꽃 #EF4444→#F59E0B.
실행:  python3 tools/make_pwa_icons.py
출력:  icons/icon-192.png  icons/icon-512.png
       icons/icon-maskable-512.png  icons/apple-touch-icon.png
       icons/favicon-32.png
"""
import math
import os

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "icons")
os.makedirs(OUT, exist_ok=True)

NAVY_TOP = (23, 33, 58)
NAVY_BOT = (11, 18, 32)
FLAME_TOP = (239, 68, 68)
FLAME_BOT = (245, 158, 11)
INNER_TOP = (253, 230, 138)
INNER_BOT = (253, 186, 116)


def vgrad(size, top, bot):
    """세로 그라데이션 이미지."""
    w, h = size
    img = Image.new("RGB", (1, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(1, h - 1)
        d.point((0, y), tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)))
    return img.resize((w, h), Image.BICUBIC)


def bezier(pts, steps=120):
    """드 카스텔조 알고리즘(3차 베지어)."""
    p0, p1, p2, p3 = pts
    out = []
    for i in range(steps + 1):
        t = i / steps
        x = ((1 - t) ** 3) * p0[0] + 3 * ((1 - t) ** 2) * t * p1[0] + 3 * (1 - t) * t * t * p2[0] + t ** 3 * p3[0]
        y = ((1 - t) ** 3) * p0[1] + 3 * ((1 - t) ** 2) * t * p1[1] + 3 * (1 - t) * t * t * p2[1] + t ** 3 * p3[1]
        out.append((x, y))
    return out


def flame_path(cx, top_y, width, height):
    """불꽃 외곽 — 아래는 둥근 배, 위로 뾰족하게 휘어진 3차 베지어."""
    bw = width / 2.0
    bot_y = top_y + height
    left = [(-bw, bot_y), (-bw * 1.02, top_y + height * 0.52),
            (-bw * 0.30, top_y + height * 0.20), (0, top_y)]
    right = [(bw, bot_y), (bw * 1.02, top_y + height * 0.52),
             (bw * 0.30, top_y + height * 0.20), (0, top_y)]
    pts = []
    # 왼쪽 위 → 뾰족한 꼭대기
    pts += bezier([(cx + left[0][0], left[0][1]), (cx + left[1][0], left[1][1]),
                   (cx + left[2][0], left[2][1]), (cx + left[3][0], left[3][1])])
    # 꼭대기 → 오른쪽 아래
    pts += bezier([(cx + right[3][0], right[3][1]), (cx + right[2][0], right[2][1]),
                   (cx + right[1][0], right[1][1]), (cx + right[0][0], right[0][1])])
    # 아래 둥근 배
    arc = []
    for i in range(61):
        a = math.pi * i / 60.0  # 0 → pi
        arc.append((cx + math.cos(a) * bw, bot_y + math.sin(a) * bw * 0.34))
    pts += arc
    return pts


def build(px, pad_ratio=0.0, rounded=True, bg_alpha=255):
    S = px * 4  # 4배 슈퍼샘플
    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))

    inner = S * (1 - 2 * pad_ratio)
    off = (S - inner) / 2
    inner_i = int(inner)
    mask = Image.new("L", (inner_i, inner_i), 0)
    md = ImageDraw.Draw(mask)
    if rounded:
        md.rounded_rectangle([0, 0, inner_i - 1, inner_i - 1], radius=int(inner * 0.225), fill=255)
    else:
        md.rectangle([0, 0, inner_i - 1, inner_i - 1], fill=255)
    bg = vgrad((inner_i, inner_i), NAVY_TOP, NAVY_BOT).convert("RGBA")
    canvas.paste(bg, (int(off), int(off)), mask)

    # 은은한 붉은 기운(불꽃 뒤 후광)
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gc = S / 2
    gr = inner * 0.40
    gd.ellipse([gc - gr, S * 0.52 - gr, gc + gr, S * 0.52 + gr], fill=(239, 68, 68, 70))
    glow = glow.filter(ImageFilter.GaussianBlur(S * 0.055))
    canvas = Image.alpha_composite(canvas, glow)

    # ── 펼친 책 (아래) — 가운데 책등을 비우고 바깥쪽 페이지가 살짝 들린 모양 ──
    book = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bd = ImageDraw.Draw(book)
    bw = inner * 0.66          # 펼친 책 전체 폭
    bh = inner * 0.175         # 페이지 높이
    lift = bh * 0.22           # 바깥쪽 들린 높이
    by = S * 0.615             # 책등(가운데) 위쪽 y
    gap = S * 0.010            # 책등 틈
    for sign in (-1, 1):
        xo = S / 2 + sign * (bw / 2)
        xi = S / 2 + sign * gap
        bd.polygon([(xi, by), (xo, by - lift), (xo, by - lift + bh), (xi, by + bh)], fill=(250, 250, 252, 245))
        # 바깥 페이지 끝단 살짝 휘어 오린 표현용 밝은 모서리
        edge = max(1, int(S * 0.004))
        bd.line([(xo, by - lift), (xo, by - lift + bh)], fill=(255, 255, 255, 190), width=edge)
    canvas = Image.alpha_composite(canvas, book)

    # ── 불꽃 ────────────────────────────────────────
    top_y = S * 0.115
    fh = S * 0.505
    fw = inner * 0.425
    outer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    od = ImageDraw.Draw(outer)
    od.polygon(flame_path(S / 2, top_y, fw, fh), fill=(255, 255, 255, 255))
    grad = vgrad((S, S), FLAME_TOP, FLAME_BOT).convert("RGBA")
    canvas.paste(grad, (0, 0), outer)

    inner_pts = flame_path(S / 2, top_y + fh * 0.30, fw * 0.50, fh * 0.62)
    il = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(il).polygon(inner_pts, fill=(255, 255, 255, 255))
    igrad = vgrad((S, S), INNER_TOP, INNER_BOT).convert("RGBA")
    canvas.paste(igrad, (0, 0), il)

    return canvas.resize((px, px), Image.LANCZOS)


def main():
    # any-purpose 아이콘 (모서리 둥근 사각형, 투명 여백)
    build(512).save(os.path.join(OUT, "icon-512.png"))
    build(192).save(os.path.join(OUT, "icon-192.png"))
    # maskable — 안전 영역(가운데 80%)을 지키도록 여백을 준 정사각 배경
    build(512, pad_ratio=0.09, rounded=False).save(os.path.join(OUT, "icon-maskable-512.png"))
    # iOS 홈 화면 — 투명도 없는 정사각형(시스템이 모서리를 깎는다)
    build(180, pad_ratio=0.0, rounded=False).save(os.path.join(OUT, "apple-touch-icon.png"))
    build(32).save(os.path.join(OUT, "favicon-32.png"))
    for f in sorted(os.listdir(OUT)):
        p = os.path.join(OUT, f)
        print(f, os.path.getsize(p), Image.open(p).size, Image.open(p).mode)


if __name__ == "__main__":
    main()

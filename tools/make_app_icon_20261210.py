#!/usr/bin/env python3
"""소방패스 앱 아이콘 생성 — 풀블리드(모서리 여백·투명 0) + 중앙 소방 엔지니어링 엠블럼.

- 배경: 딥 네이비 #0B132B -> 로열 블루 #1E3A8A 대각 그라데이션, 512 전체 채움(불투명)
- 엠블럼: 방패 + 골드/오렌지 불꽃 + 기하학 제도선, 글자 없음
- 2048px 로 그린 뒤 LANCZOS 로 축소(4x 슈퍼샘플) — 뭉개짐·계단 없음
"""
import math
from PIL import Image, ImageDraw, ImageFilter

S = 2048  # 작업 해상도

NAVY = (0x0B, 0x13, 0x2B)
ROYAL = (0x1E, 0x3A, 0x8A)
GLOW = (0x25, 0x63, 0xEB)
GOLD = (0xF5, 0x9E, 0x0B)
GOLD_L = (0xFC, 0xD3, 0x4D)
ORANGE = (0xF9, 0x73, 0x16)
AMBER = (0xFB, 0xBF, 0x24)
CORE = (0xFE, 0xF3, 0xC7)
LINE_BLUE = (0x60, 0xA5, 0xFA)

# ---- 로컬 1000 좌표계 (중심 500,500) ----
SHIELD_TOP, SHIELD_BOTTOM, SHIELD_HALF = 250, 792, 198
OY = -14.0  # 엠블럼 세로 보정


def lerp(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(round(c1[i] + (c2[i] - c1[i]) * t)) for i in range(3))


def diagonal_bg(size):
    base = Image.new("RGB", (size, size), NAVY)
    px = base.load()
    for y in range(size):
        for x in range(size):
            t = (x * 0.45 + y * 0.55) / size
            px[x, y] = lerp(NAVY, ROYAL, t)
    return base


def radial(size, cx, cy, radius, strength, power=1.6):
    g = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(g)
    steps = 48
    for i in range(steps, 0, -1):
        r = radius * i / steps
        v = int(255 * strength * (1 - i / steps) ** power)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=v)
    return g.filter(ImageFilter.GaussianBlur(max(2, radius * 0.05)))


def bez(p0, p1, p2, p3, n=64):
    pts = []
    for i in range(n + 1):
        t = i / n
        mt = 1 - t
        x = mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0]
        y = mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1]
        pts.append((x, y))
    return pts


def path(segments, start, n=64):
    pts = [start]
    cur = start
    for p1, p2, p3 in segments:
        pts += bez(cur, p1, p2, p3, n)[1:]
        cur = p3
    return pts


def to_canvas(pts, u, cx, cy):
    return [(cx + (p[0] - 500) * u, cy + (p[1] - 500 + OY) * u) for p in pts]


def shield_local():
    hw, top, bot = SHIELD_HALF, SHIELD_TOP, SHIELD_BOTTOM
    pts = [(500 - hw, top + 20), (500 - hw + 20, top), (500 + hw - 20, top), (500 + hw, top + 20)]
    pts += bez((500 + hw, top + 20), (500 + hw, 430), (500 + 128, 646), (500, bot))[1:]
    pts += bez((500, bot), (500 - 128, 646), (500 - hw, 430), (500 - hw, top + 20))[1:]
    return pts


def flame_local():
    return path(
        [
            ((512, 430), (578, 482), (586, 562)),
            ((592, 630), (546, 684), (500, 684)),
            ((454, 684), (408, 630), (414, 562)),
            ((422, 482), (488, 430), (500, 338)),
        ],
        (500, 336),
    )


def core_local():
    return path(
        [
            ((508, 510), (552, 552), (556, 600)),
            ((560, 644), (532, 672), (500, 672)),
            ((468, 672), (440, 644), (444, 600)),
            ((448, 552), (492, 510), (500, 466)),
        ],
        (500, 468),
    )


def vgrad(size, y0, y1, c1, c2):
    g = Image.new("RGBA", (size, size), c1 + (255,))
    gd = g.load()
    h = max(1.0, float(y1 - y0))
    for y in range(size):
        c = lerp(c1, c2, (y - y0) / h)
        for x in range(size):
            gd[x, y] = c + (255,)
    return g


def build(scale_emblem, out_size, path_out, bold=1.0):
    canvas = diagonal_bg(S).convert("RGBA")

    # 중앙 글로우 + 하단 비네트
    g = radial(S, S * 0.5, S * 0.46, S * 0.42, 0.42)
    canvas = Image.composite(Image.new("RGB", (S, S), GLOW).convert("RGBA"), canvas,
                             g.point(lambda v: int(v * 0.45)))
    v = radial(S, S * 0.5, S * 1.10, S * 0.78, 1.0, 1.3)
    canvas = Image.composite(Image.new("RGB", (S, S), (0x05, 0x0A, 0x18)).convert("RGBA"), canvas,
                             v.point(lambda v: int(v * 0.5)))

    cx = cy = S / 2
    u = (S * scale_emblem) / 1000.0

    # ---- 방패 뒤 원형 제도 눈금 ----
    ring = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring)
    R = 336 * u
    for start in (14, 104, 194, 284):
        rd.arc([cx - R, cy - R, cx + R, cy + R], start=start, end=start + 68,
               fill=LINE_BLUE + (92,), width=max(2, int(4 * u)))
    for ang in (40, 140, 220, 320):
        a = math.radians(ang)
        r1, r2 = 336 * u, 366 * u
        rd.line([cx + r1 * math.cos(a), cy + r1 * math.sin(a),
                 cx + r2 * math.cos(a), cy + r2 * math.sin(a)],
                fill=GOLD + (190,), width=max(2, int(5 * u)))
    canvas = Image.alpha_composite(canvas, ring)

    # ---- 방패 ----
    sh = to_canvas(shield_local(), u, cx, cy)
    sh_mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(sh_mask).polygon(sh, fill=255)

    ys = [p[1] for p in sh]
    body = vgrad(S, min(ys), max(ys), (0x09, 0x11, 0x24), (0x12, 0x27, 0x52))
    canvas.paste(body, (0, 0), sh_mask)

    # 방패 내부 제도선 — 방패 마스크로 클립
    bp = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bpd = ImageDraw.Draw(bp)

    def L(x1, y1, x2, y2, col, w):
        bpd.line([cx + (x1 - 500) * u, cy + (y1 - 500 + OY) * u,
                  cx + (x2 - 500) * u, cy + (y2 - 500 + OY) * u],
                 fill=col, width=max(1, int(w * u)))

    # 바닥 기준선 + 눈금
    yb = 726
    L(402, yb, 598, yb, LINE_BLUE + (86,), 3.2)
    for i in range(-3, 4):
        L(500 + i * 32.6, yb - 13, 500 + i * 32.6, yb + 13, LINE_BLUE + (70,), 2.4)
    # 상단 모서리 브래킷(제도 표시)
    for sx in (-1, 1):
        L(500 + sx * 140, 300, 500 + sx * 100, 300, LINE_BLUE + (70,), 2.6)
        L(500 + sx * 140, 300, 500 + sx * 140, 340, LINE_BLUE + (70,), 2.6)
    bp.putalpha(Image.composite(bp.getchannel("A"), Image.new("L", (S, S), 0), sh_mask))
    canvas = Image.alpha_composite(canvas, bp)

    # 방패 테두리 — 골드 이중선
    border = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bd = ImageDraw.Draw(border)
    bd.line(sh + [sh[0]], fill=GOLD + (255,), width=max(3, int(12 * u * bold)), joint="curve")
    inner = [(cx + (x - cx) * 0.945, cy + (y - cy) * 0.945) for x, y in sh]
    bd.line(inner + [inner[0]], fill=(0xF8, 0xFA, 0xFC, 52), width=max(1, int(3 * u)), joint="curve")
    canvas = Image.alpha_composite(canvas, border)

    # ---- 불꽃 ----
    fl = to_canvas(flame_local(), u, cx, cy)
    fl_mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(fl_mask).polygon(fl, fill=255)
    fl_mask = fl_mask.filter(ImageFilter.GaussianBlur(0.8))

    halo = fl_mask.filter(ImageFilter.GaussianBlur(34 * u))
    halo_img = Image.new("RGBA", (S, S), (0xF9, 0x73, 0x16, 0))
    halo_img.putalpha(halo.point(lambda val: int(val * 0.34)))
    canvas = Image.alpha_composite(canvas, halo_img)

    fys = [p[1] for p in fl]
    canvas.paste(vgrad(S, min(fys), max(fys), AMBER, ORANGE), (0, 0), fl_mask)

    # 속불꽃
    co = to_canvas(core_local(), u, cx, cy)
    co_mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(co_mask).polygon(co, fill=255)
    cys = [p[1] for p in co]
    canvas.paste(vgrad(S, min(cys), max(cys), CORE, GOLD_L), (0, 0), co_mask)
    ImageDraw.Draw(canvas).line(co + [co[0]], fill=(0xFF, 0xFF, 0xFF, 40),
                                width=max(1, int(2.4 * u)), joint="curve")

    out = canvas.convert("RGB").resize((out_size, out_size), Image.LANCZOS)
    out.save(path_out, "PNG", optimize=True)
    return path_out


if __name__ == "__main__":
    base = "icons"
    build(0.940, 512, f"{base}/icon-512.png")
    build(0.940, 192, f"{base}/icon-192.png", bold=1.15)
    build(0.780, 512, f"{base}/icon-maskable-512.png")   # 안전영역(지름 80%) 안쪽
    build(0.940, 180, f"{base}/apple-touch-icon.png", bold=1.05)
    build(0.980, 32, f"{base}/favicon-32.png", bold=2.1)
    print("done")

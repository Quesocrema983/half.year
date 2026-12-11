"""Genera todos los recursos visuales (PNG) con PIL: pixel-art Win98 rosa.

Todo procedural, determinista y con licencias limpias (W95F es OFL).
Los iconos se dibujan en rejilla 32x32 (o 24/16) con contorno oscuro,
paleta limitada y escalado nearest en pygame: cero blur.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFont

from src import config as C

ASSET_VERSION = "chicago-pink-4"

OUT = (74, 30, 50)
PINK = (244, 88, 148)
PINK_D = (198, 32, 100)
PINK_L = (255, 150, 190)
PINK_XL = (255, 205, 228)
CREAM = (246, 238, 214)
CREAM_D = (196, 176, 138)

HEART = [
    "01101100",
    "11111110",
    "11111110",
    "11111110",
    "01111100",
    "00111000",
    "00010000",
]


def _canvas(w, h=None):
    return Image.new("RGBA", (w, h or w), (0, 0, 0, 0))


def R(img, x, y, w, h, c):
    if w <= 0 or h <= 0:
        return
    ImageDraw.Draw(img).rectangle([x, y, x + w - 1, y + h - 1], fill=c)


def heart_pattern(img, x, y, cell, fill, hi, lo, outline=OUT):
    """Corazon bitmap con contorno, brillo y sombra."""
    rows, cols = len(HEART), len(HEART[0])
    # contorno (dilatacion)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            for r, row in enumerate(HEART):
                for c_, ch_ in enumerate(row):
                    if ch_ == "1":
                        R(img, x + (c_ + dx) * cell, y + (r + dy) * cell,
                          cell, cell, outline)
    for r, row in enumerate(HEART):
        for c_, ch_ in enumerate(row):
            if ch_ != "1":
                continue
            col = fill
            if r == 0 and c_ in (1, 4):
                col = hi
            elif r >= 3 and c_ > 3:
                col = lo
            elif r >= 4:
                col = lo
            R(img, x + c_ * cell, y + r * cell, cell, cell, col)


# ---------------------------------------------------------------- iconos app
def icon_messages():
    img = _canvas(32)
    # burbuja con esquinas recortadas
    R(img, 5, 3, 22, 20, OUT)
    R(img, 3, 5, 26, 16, OUT)
    R(img, 6, 4, 20, 18, PINK)
    R(img, 4, 6, 24, 14, PINK)
    R(img, 5, 4, 3, 2, PINK_L)
    # cola
    R(img, 7, 23, 6, 3, OUT)
    R(img, 8, 24, 4, 3, PINK_D)
    R(img, 10, 26, 4, 3, OUT)
    R(img, 11, 27, 3, 2, PINK_D)
    # corazon blanco dentro (una sola pasada, con contorno rosa oscuro)
    heart_pattern(img, 10, 9, 2, (255, 255, 255), (255, 235, 245),
                  (255, 214, 234), outline=(198, 32, 100))
    return img


def icon_letter():
    img = _canvas(32)
    # hoja con esquina doblada
    R(img, 6, 2, 20, 27, OUT)
    R(img, 7, 3, 18, 25, (255, 255, 255))
    # doblez
    R(img, 20, 3, 5, 5, (222, 214, 208))
    for i in range(5):
        R(img, 19 + i, 3 + i, 1, 1, CREAM_D)
    # lineas de texto
    R(img, 10, 7, 13, 2, (120, 132, 168))
    R(img, 10, 11, 13, 2, (120, 132, 168))
    # corazon-sello (encaja dentro de la hoja)
    heart_pattern(img, 7, 16, 2, PINK, PINK_L, PINK_D)
    return img


def icon_spotify():
    img = _canvas(32)
    d = ImageDraw.Draw(img)
    d.ellipse([1, 1, 30, 30], fill=(18, 140, 60))
    d.ellipse([2, 2, 29, 29], fill=(30, 215, 96))
    d.ellipse([1, 1, 30, 30], outline=OUT, width=1)
    # tres arcos blancos (logo espiritual)
    for i, (w, thick) in enumerate([(11, 3), (15, 3), (19, 3)]):
        d.arc([16 - w, 10 + i * 5, 15 + w, 24 + i * 5],
              20, 160, fill=(255, 255, 255), width=thick)
    # brillo
    d.arc([4, 4, 27, 27], 210, 300, fill=(160, 255, 190), width=2)
    return img


def icon_minecraft():
    img = _canvas(32)
    d = ImageDraw.Draw(img)
    # bloque isometrico
    top = [(16, 3), (28, 9), (16, 15), (4, 9)]
    left = [(4, 9), (16, 15), (16, 28), (4, 22)]
    right = [(16, 15), (28, 9), (28, 22), (16, 28)]
    d.polygon(left, fill=(140, 95, 60))
    d.polygon(right, fill=(108, 72, 46))
    d.polygon(top, fill=(110, 190, 80))
    # textura pasto
    R(img, 8, 6, 2, 2, (140, 210, 100))
    R(img, 20, 6, 2, 2, (140, 210, 100))
    R(img, 14, 10, 2, 2, (88, 160, 66))
    # textura tierra
    R(img, 8, 17, 2, 2, (120, 80, 50))
    R(img, 21, 16, 2, 2, (92, 60, 38))
    R(img, 10, 23, 2, 2, (120, 80, 50))
    R(img, 21, 22, 2, 2, (92, 60, 38))
    # contorno
    d.line([*top[0], *top[1], *top[2], *top[3], *top[0]], fill=OUT, width=1)
    d.line([*left[0], *left[1], *left[2], *left[3], *left[0]], fill=OUT, width=1)
    d.line([*right[0], *right[1], *right[2], *right[3], *right[0]], fill=OUT, width=1)
    return img


def icon_calendar():
    img = _canvas(32)
    # espirales
    R(img, 8, 2, 3, 7, OUT)
    R(img, 9, 3, 1, 5, (180, 184, 190))
    R(img, 21, 2, 3, 7, OUT)
    R(img, 22, 3, 1, 5, (180, 184, 190))
    # hoja
    R(img, 3, 6, 26, 24, OUT)
    R(img, 4, 7, 24, 22, (255, 255, 255))
    R(img, 4, 7, 24, 6, PINK_D)
    R(img, 4, 7, 24, 2, PINK)
    # numero 12 en pixel font
    try:
        f = ImageFont.truetype(os.path.join(C.FONT_DIR, "W95F.otf"), 13)
        ImageDraw.Draw(img).text((11, 14), "12", font=f, fill=(56, 20, 36))
    except Exception:
        R(img, 11, 15, 10, 2, (56, 20, 36))
    # corazoncito pixel (sin glifo de fuente)
    heart_pattern(img, 12, 22, 1, PINK, PINK_L, PINK_D, outline=OUT)
    return img


def icon_calculator():
    img = _canvas(32)
    R(img, 5, 2, 22, 28, OUT)
    R(img, 6, 3, 20, 26, (176, 180, 186))
    # LCD
    R(img, 8, 5, 16, 7, (30, 34, 30))
    R(img, 9, 6, 14, 5, (198, 214, 158))
    R(img, 10, 7, 6, 3, (52, 66, 36))
    # teclas
    for r in range(3):
        for c_ in range(3):
            x = 8 + c_ * 6
            y = 15 + r * 5
            col = PINK if r == 0 and c_ == 2 else (228, 224, 214)
            R(img, x, y, 5, 4, col)
            R(img, x, y, 5, 1, (255, 255, 255) if col != PINK else PINK_L)
            R(img, x + 1, y + 1, 4, 3, col)
    R(img, 8, 15, 11, 4, (255, 214, 120))   # teclas largas arriba
    R(img, 8, 15, 11, 1, (255, 240, 190))
    return img


def icon_things():
    img = _canvas(32)
    # nota adhesiva
    R(img, 4, 5, 24, 23, OUT)
    R(img, 5, 6, 22, 21, (255, 238, 150))
    R(img, 5, 6, 22, 2, (255, 248, 190))
    # doblez esquina
    for i in range(5):
        R(img, 27 - i, 27 - i, 1, 1, (232, 202, 96))
    # pincho
    R(img, 14, 1, 5, 5, OUT)
    R(img, 15, 2, 3, 3, (206, 62, 72))
    R(img, 15, 2, 1, 1, (255, 160, 168))
    # corazon garabateado
    heart_pattern(img, 11, 12, 2, PINK, PINK_L, PINK_D)
    return img


def icon_important():
    img = _canvas(32)
    # sobre
    R(img, 2, 8, 28, 18, OUT)
    R(img, 3, 9, 26, 16, CREAM)
    # solapa
    d = ImageDraw.Draw(img)
    d.polygon([(3, 9), (29, 9), (16, 19)], fill=(238, 228, 198))
    d.line([(3, 9), (16, 19)], fill=CREAM_D, width=1)
    d.line([(29, 9), (16, 19)], fill=CREAM_D, width=1)
    d.line([(3, 25), (16, 19)], fill=CREAM_D, width=1)
    d.line([(29, 25), (16, 19)], fill=CREAM_D, width=1)
    # sello de lacre
    d.ellipse([10, 15, 22, 27], fill=(120, 26, 30))
    d.ellipse([11, 16, 21, 26], fill=(146, 38, 42))
    d.ellipse([12, 17, 20, 25], fill=(170, 58, 62))
    heart_pattern(img, 13, 18, 1, (238, 206, 206), (255, 230, 230),
                  (220, 170, 170), outline=(120, 26, 30))
    return img


# ---------------------------------------------------------------- iconos sistema
def icon_heart(size=32):
    cell = size // 9
    img = _canvas(size)
    off = (size - 8 * cell) // 2
    heart_pattern(img, off, off, cell, PINK, PINK_XL, PINK_D)
    return img


def icon_heart_big():
    img = _canvas(170)
    heart_pattern(img, 15, 18, 18, PINK, (255, 214, 235), (170, 20, 84))
    return img


def icon_heart_taskbar():
    img = _canvas(16)
    heart_pattern(img, 2, 3, 2, (255, 120, 170), (255, 205, 228), PINK_D)
    return img


def icon_flag():
    img = _canvas(20)
    panes = [(1, 1), (10, 1), (1, 10), (10, 10)]
    cols = [(255, 120, 170), (236, 60, 130), (255, 170, 200), (198, 32, 100)]
    for (x, y), c_ in zip(panes, cols):
        R(img, x, y, 8, 8, OUT)
        R(img, x + 1, y + 1, 6, 6, c_)
        R(img, x + 1, y + 1, 6, 2, tuple(min(255, v + 40) for v in c_))
    return img


def icon_volume(off=False):
    img = _canvas(16)
    R(img, 1, 6, 3, 4, OUT)
    R(img, 4, 4, 2, 8, OUT)
    R(img, 6, 2, 2, 12, OUT)
    if not off:
        R(img, 10, 5, 1, 1, OUT)
        R(img, 11, 4, 1, 3, OUT)
        R(img, 11, 9, 1, 3, OUT)
        R(img, 10, 12, 1, 1, OUT)
        R(img, 13, 2, 1, 2, OUT)
        R(img, 14, 4, 1, 8, OUT)
        R(img, 13, 12, 1, 2, OUT)
    else:
        R(img, 10, 4, 2, 2, (200, 40, 60))
        R(img, 12, 6, 2, 2, (200, 40, 60))
        R(img, 14, 8, 1, 1, (200, 40, 60))
        R(img, 12, 8, 2, 2, (200, 40, 60))
        R(img, 10, 10, 2, 2, (200, 40, 60))
    return img


def _round_icon(bg, fg_draw):
    img = _canvas(34)
    d = ImageDraw.Draw(img)
    d.ellipse([1, 1, 32, 32], fill=OUT)
    d.ellipse([2, 2, 31, 31], fill=bg)
    fg_draw(img, d)
    return img


def icon_info():
    def fg(img, d):  # noqa: ARG001
        R(img, 15, 8, 4, 4, (255, 255, 255))
        R(img, 15, 14, 4, 11, (255, 255, 255))
    return _round_icon(PINK, fg)


def icon_error():
    def fg(img, d):  # noqa: ARG001
        for i in range(9):
            R(img, 9 + i, 9 + i, 2, 2, (255, 255, 255))
            R(img, 9 + i, 22 - i, 2, 2, (255, 255, 255))
    return _round_icon((206, 42, 52), fg)


def icon_warn():
    img = _canvas(34)
    d = ImageDraw.Draw(img)
    d.polygon([(17, 2), (32, 30), (2, 30)], fill=OUT)
    d.polygon([(17, 5), (29, 28), (5, 28)], fill=(255, 214, 84))
    R(img, 15, 11, 4, 9, (74, 50, 10))
    R(img, 15, 22, 4, 3, (74, 50, 10))
    return img


def icon_question():
    def fg(img, d):
        try:
            f = ImageFont.truetype(os.path.join(C.FONT_DIR, "W95F.otf"), 20)
            d.text((11, 5), "?", font=f, fill=(255, 255, 255))
        except Exception:
            R(img, 13, 8, 8, 3, (255, 255, 255))
    return _round_icon(PINK_D, fg)


# ---------------------------------------------------------------- start menu
def icon_folder():
    img = _canvas(24)
    R(img, 2, 5, 20, 4, OUT)
    R(img, 3, 6, 18, 3, (214, 168, 52))
    R(img, 2, 8, 20, 12, OUT)
    R(img, 3, 9, 18, 10, (255, 214, 84))
    R(img, 3, 9, 18, 3, (255, 238, 150))
    return img


def icon_help():
    img = _canvas(24)
    R(img, 3, 3, 18, 18, OUT)
    R(img, 4, 4, 16, 16, (255, 255, 255))
    R(img, 2, 3, 3, 18, PINK_D)
    try:
        f = ImageFont.truetype(os.path.join(C.FONT_DIR, "W95F.otf"), 13)
        ImageDraw.Draw(img).text((9, 5), "?", font=f, fill=PINK_D)
    except Exception:
        R(img, 9, 7, 6, 2, PINK_D)
    return img


def icon_run():
    img = _canvas(24)
    R(img, 2, 4, 20, 16, OUT)
    R(img, 3, 5, 18, 14, (255, 255, 255))
    R(img, 3, 5, 18, 4, PINK_D)
    R(img, 3, 5, 18, 2, PINK)
    # flecha
    for i in range(5):
        R(img, 8 + i, 11 - i, 2, 2, (40, 140, 80))
    R(img, 8, 8, 2, 8, (40, 140, 80))
    return img


def icon_shutdown():
    img = _canvas(24)
    d = ImageDraw.Draw(img)
    d.arc([4, 4, 19, 19], 200, 340, fill=PINK_D, width=3)
    d.arc([4, 4, 19, 19], 20, 160, fill=PINK_D, width=3)
    R(img, 10, 2, 3, 9, PINK_D)
    R(img, 10, 2, 3, 2, PINK)
    return img


def icon_settings():
    img = _canvas(24)
    cx = cy = 12
    for i in range(8):
        a = math.pi * 2 * i / 8
        x = cx + math.cos(a) * 7.5
        y = cy + math.sin(a) * 7.5
        R(img, int(x) - 2, int(y) - 2, 4, 4, OUT)
    d = ImageDraw.Draw(img)
    d.ellipse([6, 6, 17, 17], fill=OUT)
    d.ellipse([7, 7, 16, 16], fill=(180, 184, 190))
    d.ellipse([10, 10, 13, 13], fill=(255, 255, 255))
    return img


def icon_find():
    img = _canvas(24)
    d = ImageDraw.Draw(img)
    d.ellipse([3, 3, 15, 15], fill=(255, 255, 255), outline=OUT, width=2)
    d.ellipse([6, 6, 12, 12], outline=PINK_D, width=2)
    for i in range(6):
        R(img, 14 + i, 14 + i, 3, 3, OUT)
    return img


def icon_mail_toast():
    return icon_important().resize((32, 32))


# ---------------------------------------------------------------- wallpaper
def make_wallpaper():
    W, H = C.VW, C.VH
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    top, bot = (216, 88, 138), (200, 72, 124)
    # gradiente con BANDAS muy sutiles (casi solido, como un CRT de epoca)
    steps = 10
    for y in range(H):
        t = y / (H - 1)
        q = int(t * steps) / steps
        col = (int(top[0] + (bot[0] - top[0]) * q),
               int(top[1] + (bot[1] - top[1]) * q),
               int(top[2] + (bot[2] - top[2]) * q))
        d.line([(0, y), (W - 1, y)], fill=col)
    img = img.convert("RGBA")
    # corazon gigante fantasma centrado
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cell = 16
    hx, hy = (W - 8 * cell) // 2, (H - 7 * cell) // 2 - 10
    od = ImageDraw.Draw(overlay)
    for r, row in enumerate(HEART):
        for c_, ch_ in enumerate(row):
            if ch_ == "1":
                od.rectangle([hx + c_ * cell, hy + r * cell,
                              hx + (c_ + 1) * cell - 1, hy + (r + 1) * cell - 1],
                             fill=(255, 170, 205, 16))
    img = Image.alpha_composite(img, overlay)
    # corazoncitos suaves esparcidos (deterministas)
    rnd = random.Random(66)
    overlay2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od2 = ImageDraw.Draw(overlay2)
    for _ in range(7):
        x = rnd.randrange(60, W - 100)
        y = rnd.randrange(60, H - 140)
        cell = rnd.choice((4, 5, 6))
        for r, row in enumerate(HEART):
            for c_, ch_ in enumerate(row):
                if ch_ == "1":
                    od2.rectangle([x + c_ * cell, y + r * cell,
                                   x + (c_ + 1) * cell - 1, y + (r + 1) * cell - 1],
                                 fill=(255, 190, 215, 26))
    img = Image.alpha_composite(img, overlay2)
    # marca de agua esquina inferior derecha (como el beta de Win98)
    wm = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    wd = ImageDraw.Draw(wm)
    try:
        f1 = ImageFont.truetype(os.path.join(C.FONT_DIR, "W95F.otf"), 30)
        f2 = ImageFont.truetype(os.path.join(C.FONT_DIR, "W95F.otf"), 15)
        wd.text((W - 226, H - 96), "HALF.YEAR", font=f1,
                fill=(255, 255, 255, 120), stroke_width=1,
                stroke_fill=(90, 20, 50, 120))
        wd.text((W - 226, H - 58), "edicion 6 meses · 12.12.2026", font=f2,
                fill=(255, 230, 240, 110), stroke_width=1,
                stroke_fill=(90, 20, 50, 110))
    except Exception:
        pass
    img = Image.alpha_composite(img, wm)
    return img


# ---------------------------------------------------------------- emojis chat
# Emojis dibujados a mano en rejilla pixel (mismo estilo que los iconos):
# cero licencias, cero fuentes externas. El FontBook los mete inline en el
# texto de los mensajes igual que un glifo mas.

E_YEL = (255, 213, 82)        # cara: relleno
E_YEL_H = (255, 242, 168)     # cara: brillo
E_YEL_O = (110, 74, 16)       # cara: contorno
E_DARK = (46, 26, 12)         # ojos / boca
E_TEAR = (100, 180, 255)      # lagrima
E_RED = (232, 46, 84)         # corazon: relleno
E_RED_H = (255, 122, 152)
E_RED_D = (160, 18, 52)
E_RED_O = (74, 10, 30)
E_GOLD = (240, 196, 110)      # manos: relleno
E_GOLD_H = (255, 230, 180)
E_GOLD_D = (176, 130, 60)
E_SKIN_O = (96, 60, 22)

LEGEND_FACE = {"o": E_YEL_O, "f": E_YEL, "h": E_YEL_H, "e": E_DARK,
               "w": (255, 255, 255), "t": E_TEAR, "m": E_DARK}
LEGEND_PRAY = {"o": E_SKIN_O, "f": E_GOLD, "h": E_GOLD_H, "l": E_GOLD_D}

PLEADING = [
    "..oooooo..",
    ".ohfffffo.",
    "oeewffeewo",
    "oeeffeeefo",
    "oeeffeeefo",
    "offffffffo",
    "offfmmfffo",
    ".offffffo.",
    "..oooooo..",
]

TEARS = [
    "..oooooo..",
    ".ohfffffo.",
    "ofewffewfo",
    "ofeeffeefo",
    "ofttfftffo",
    "ofttfftffo",
    "offfmmfffo",
    ".offffffo.",
    "..oooooo..",
]

SAD = [
    "..oooooo..",
    ".ohfffffo.",
    "ohfffffffo",
    "ofeeffeefo",
    "ofeeffeefo",
    "offfmmfffo",
    "offmffmffo",
    ".offffffo.",
    "..oooooo..",
]

PRAY = [
    "..o.o....o.o..",
    "..o.o....o.o..",
    ".offfo..offfo.",
    "offffo..offffo",
    "offffo..offffo",
    "lffffo..offffl",
    "lffffo..offffl",
    ".offfo..offfo.",
    ".offo....offo.",
    ".offo....offo.",
    ".oooo....oooo.",
]


def _grid_emoji(rows, legend, cell=2):
    """Dibuja una rejilla de emojis (chars -> colores) a PNG pixel-art."""
    h = len(rows)
    w = max(len(r) for r in rows)
    img = _canvas(w * cell, h * cell)
    d = ImageDraw.Draw(img)
    for r, row in enumerate(rows):
        for c_, ch_ in enumerate(row):
            col = legend.get(ch_)
            if col is not None:
                d.rectangle([c_ * cell, r * cell,
                             (c_ + 1) * cell - 1, (r + 1) * cell - 1],
                            fill=col)
    return img


def emoji_heart():
    img = _canvas(20, 20)
    heart_pattern(img, 3, 4, 2, E_RED, E_RED_H, E_RED_D, outline=E_RED_O)
    return img


def emoji_heart_broken():
    img = _canvas(20, 20)
    heart_pattern(img, 3, 4, 2, E_RED, E_RED_H, E_RED_D, outline=E_RED_O)
    # grieta central ancha (celdas de la rejilla 8x7 del corazon):
    # 2 celdas de ancho arriba, cerrando en la punta inferior
    d = ImageDraw.Draw(img)
    crack = [(3, 1), (4, 1), (3, 2), (4, 2), (3, 3), (4, 3),
             (3, 4), (4, 4), (3, 5), (3, 6)]
    for cx, cy in crack:
        px, py = 3 + cx * 2, 4 + cy * 2
        d.rectangle([px, py, px + 1, py + 1], fill=(0, 0, 0, 0))
    return img


def emoji_pleading():
    return _grid_emoji(PLEADING, LEGEND_FACE)


def emoji_tears():
    return _grid_emoji(TEARS, LEGEND_FACE)


def emoji_sad():
    return _grid_emoji(SAD, LEGEND_FACE)


def emoji_pray():
    return _grid_emoji(PRAY, LEGEND_PRAY)


# ---------------------------------------------------------------- API
def _write(img, name):
    os.makedirs(C.IMG_DIR, exist_ok=True)
    img.save(os.path.join(C.IMG_DIR, name))


def _ensure_pixel_font():
    """Decodifica W95F.otf desde assets/fonts/W95F.otf.b64 si hace falta.

    El repositorio guarda la fuente como texto base64 (W95F.otf.b64) porque
    git/GitHub maneja mal los binarios desde esta herramienta; aqui se
    reconstruye el .otf real la primera vez que se ejecuta el proyecto.
    """
    import base64
    otf = os.path.join(C.FONT_DIR, "W95F.otf")
    b64 = otf + ".b64"
    if os.path.exists(otf) or not os.path.exists(b64):
        return
    try:
        with open(b64, "r", encoding="ascii") as f:
            data = base64.b64decode("".join(f.read().split()))
        with open(otf, "wb") as f:
            f.write(data)
        print("fuente W95F.otf reconstruida desde W95F.otf.b64")
    except Exception as e:  # pragma: no cover
        print("no se pudo reconstruir W95F.otf:", e)


def _image_builders():
    """Nombre de PNG -> funcion que lo genera (se evalua solo si falta)."""
    return {
        "wallpaper.png": make_wallpaper,
        "icon_messages.png": icon_messages,
        "icon_letter.png": icon_letter,
        "icon_spotify.png": icon_spotify,
        "icon_minecraft.png": icon_minecraft,
        "icon_calendar.png": icon_calendar,
        "icon_calculator.png": icon_calculator,
        "icon_things.png": icon_things,
        "icon_important.png": icon_important,
        "heart.png": lambda: icon_heart(32),
        "heart_big.png": icon_heart_big,
        "heart_taskbar.png": icon_heart_taskbar,
        "flag.png": icon_flag,
        "volume.png": lambda: icon_volume(False),
        "volume_off.png": lambda: icon_volume(True),
        "info.png": icon_info,
        "error.png": icon_error,
        "warn.png": icon_warn,
        "question.png": icon_question,
        "mail_toast.png": icon_mail_toast,
        "folder.png": icon_folder,
        "help.png": icon_help,
        "run.png": icon_run,
        "shutdown.png": icon_shutdown,
        "settings.png": icon_settings,
        "find.png": icon_find,
        # emojis pixel-art para el chat (inline en el FontBook)
        "emoji_heart.png": emoji_heart,
        "emoji_heart_broken.png": emoji_heart_broken,
        "emoji_pleading.png": emoji_pleading,
        "emoji_tears.png": emoji_tears,
        "emoji_sad.png": emoji_sad,
        "emoji_pray.png": emoji_pray,
    }


def ensure_assets():
    """Genera los PNG que falten (o todos si cambia la version del arte).

    Verifica CADA archivo, no solo la marca de version: si el marker dice
    que esta al dia pero falta un PNG (carpeta a medias, sync incompleto),
    regenera solo los que faltan.
    """
    _ensure_pixel_font()
    os.makedirs(C.IMG_DIR, exist_ok=True)
    marker = os.path.join(C.IMG_DIR, "version.txt")
    current = None
    if os.path.exists(marker):
        with open(marker, "r", encoding="utf-8") as f:
            current = f.read().strip()
    full = current != ASSET_VERSION
    made = 0
    for name, builder in _image_builders().items():
        p = os.path.join(C.IMG_DIR, name)
        if full or not os.path.exists(p):
            _write(builder(), name)
            made += 1
    if full or made:
        with open(marker, "w", encoding="utf-8") as f:
            f.write(ASSET_VERSION)
        print(f"assets: {made} PNG generados (version {ASSET_VERSION})")

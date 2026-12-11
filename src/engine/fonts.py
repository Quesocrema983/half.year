"""FontBook: W95F (pixel, estilo MS Sans Serif de Win95) + DejaVu de apoyo.

- PixelFont envuelve una fuente base y, para los caracteres que W95F no
  trae (¿ ¡ · ° × ÷ ∞ … etc), cae a DejaVu en tamano ligeramente menor
  para que la mezcla casi no se note.
- El render se cachea por (texto, color) porque las apps dibujan cada frame.
- La API es compatible con pygame.font.Font: .render(texto, aa, color),
  .size(texto) y .get_height(), asi el codigo de las apps apenas cambia.
"""
import os

import pygame

from src import config as C

# Caracteres que W95F no cubre y deben caer a DejaVu (calculado con fontTools)
FALLBACK_CHARS = set(
    "`¡¢£¤¥¦¨©ª«¬®¯°±²³´µ¶·¸¹º»¼½¾¿×÷ĀāĂăĄąĆćĈĉĊċČčĎďĐđĒēĔĕĖėĘęĚěĜĝĞğĠġĢģ"
    "ĤĥĦħĨĩĪīĬĭĮįİıĲĳĴĵĶķĸĹĺĻļĽľĿŀŁłŃńŅņŇňŉŊŋŌōŎŏŐőŔŕŖŗŘřŚśŜŝŞşŠšŢţŤťŦŧ"
    "ŨũŪūŬŭŮůŰűŲųŴŵŶŷŹźŻżŽžſ‐‑‒–—‚„†•…‰′″‹›™←↑→↓∞■▶◀●♡♥♪♫"
)


# Emojis del chat -> sprite pixel-art generado en assets.py.
# U+2764 (corazon) con o sin variation selector U+FE0F.
EMOJI_FILES = {
    "\u2764": "emoji_heart.png",
    "\U0001F494": "emoji_heart_broken.png",
    "\U0001F97A": "emoji_pleading.png",
    "\U0001F979": "emoji_tears.png",
    "\U0001F64F": "emoji_pray.png",
    "\U0001F641": "emoji_sad.png",
}
VS16 = "\ufe0f"          # variation selector: ancho 0, se ignora
EMOJI_SCALE = 1.25        # altura del emoji relativa a la fuente
EMOJI_GAP = 1             # px de aire a la derecha del emoji

_sprite_cache = {}        # (nombre, alto) -> Surface


def emoji_sprite(name, height):
    """Carga un sprite de emoji escalado (nearest) a la altura pedida."""
    height = max(6, int(height))
    key = (name, height)
    spr = _sprite_cache.get(key)
    if spr is not None:
        return spr
    path = os.path.join(C.IMG_DIR, name)
    try:
        img = pygame.image.load(path)
    except Exception:
        img = pygame.Surface((height, height), pygame.SRCALPHA)
    h = height
    w = max(1, round(img.get_width() * h / img.get_height()))
    spr = pygame.transform.scale(img, (w, h))
    if len(_sprite_cache) > 128:
        _sprite_cache.clear()
    _sprite_cache[key] = spr
    return spr


def _load(path, size):
    if os.path.exists(path):
        try:
            return pygame.font.Font(path, size)
        except Exception:
            pass
    return pygame.font.Font(None, size)


class PixelFont:
    """Fuente con fallback por caracter + cache de render."""

    __slots__ = ("base", "alt", "alt_bold", "aa", "_cache", "_alt_aa", "height")

    def __init__(self, base, alt=None, aa=False, alt_aa=None):
        self.base = base
        self.alt = alt                       # None = base cubre todo
        self.alt_bold = None
        self.aa = aa                         # antialias para la base
        self._alt_aa = self.aa if alt_aa is None else alt_aa
        self._cache = {}
        self.height = base.get_height()

    # -------------------------------------------------- utilidades
    def _render_base(self, text, color):
        return self.base.render(text, self.aa, color)

    def _render_alt(self, text, color):
        return self.alt.render(text, self._alt_aa, color)

    def _runs(self, text):
        """Divide el texto en tramos (kind, str).

        kind: False = fuente base, True = fallback DejaVu, "emoji" = sprite.
        Devuelve None si todo lo cubre la base (camino rapido sin emojis).
        """
        needs_alt = self.alt is not None
        if not needs_alt and not any(ch in EMOJI_FILES or ch == VS16
                                     for ch in text):
            return None  # camino rapido: base cubre todo
        runs = []
        cur, cur_kind = "", False
        for ch in text:
            if ch == VS16:
                continue
            if ch in EMOJI_FILES:
                kind = "emoji"
            elif needs_alt:
                kind = ch in FALLBACK_CHARS
            else:
                kind = False
            if ch == "\n":
                if cur:
                    runs.append((cur_kind, cur))
                runs.append((None, "\n"))
                cur, cur_kind = "", False
                continue
            if cur and cur_kind != kind:
                runs.append((cur_kind, cur))
                cur = ""
            cur += ch
            cur_kind = kind
        if cur:
            runs.append((cur_kind, cur))
        return runs

    def _emoji_h(self):
        return max(6, round(self.height * EMOJI_SCALE))

    def _render_mixed(self, runs, color):
        eh = self._emoji_h()
        surfs = []
        for kind, r in runs:
            if not r or r == "\n":
                continue
            if kind == "emoji":
                spr = emoji_sprite(EMOJI_FILES[r[0]], eh)
                surfs.append((spr, True))
            else:
                s = (self._render_alt(r, color) if kind
                     else self._render_base(r, color))
                surfs.append((s, False))
        if not surfs:
            return self._render_base(" ", color)
        w = sum((s.get_width() + EMOJI_GAP) if emo else s.get_width()
                for s, emo in surfs)
        h = max(s.get_height() for s, _ in surfs)
        surf = pygame.Surface((max(1, w), h), pygame.SRCALPHA)
        x = 0
        for s, emo in surfs:
            # texto alineado arriba (como siempre), emoji anclado abajo
            surf.blit(s, (x, h - s.get_height() if emo else 0))
            x += s.get_width() + (EMOJI_GAP if emo else 0)
        return surf

    # -------------------------------------------------- API compatible pygame
    def render(self, text, antialias=True, color=(0, 0, 0)):  # noqa: ARG002
        key = (text, color)
        hit = self._cache.get(key)
        if hit is not None:
            return hit
        runs = self._runs(text or " ")
        if runs is None:
            surf = self._render_base(text or " ", color)
        else:
            # camino rapido: todo cubierto por la base
            if all(kind is False for kind, _ in runs):
                surf = self._render_base(text or " ", color)
            else:
                surf = self._render_mixed(runs, color)
        if len(self._cache) > 4000:
            self._cache.clear()
        self._cache[key] = surf
        return surf

    def size(self, text):
        runs = self._runs(text)
        if runs is None:
            return self.base.size(text)
        eh = self._emoji_h()
        w = h = 0
        for kind, r in runs:
            if r == "\n":
                continue
            if kind == "emoji":
                spr = emoji_sprite(EMOJI_FILES[r[0]], eh)
                w += spr.get_width() + EMOJI_GAP
                h = max(h, spr.get_height())
            else:
                sw, sh = (self.alt if kind else self.base).size(r)
                w += sw
                h = max(h, sh)
        return (w, h)

    def get_height(self):
        return self.base.get_height()

    def get_ascent(self):
        return self.base.get_ascent()

    def set_bold(self, flag):
        try:
            self.base.set_bold(flag)
            if self.alt is not None:
                self.alt.set_bold(flag)
        except Exception:
            pass


class FontBook:
    """Registro de fuentes del sistema. fonts[(kind, size)] -> PixelFont."""

    _UI_SIZES = (9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 20, 22, 24, 28, 32, 36, 40, 48, 56)
    _OTHER_SIZES = (9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 20, 22, 23, 24, 26, 28, 30, 34, 40, 46)

    def __init__(self):
        self._fonts = {}
        w95 = os.path.join(C.FONT_DIR, "W95F.otf")
        has_w95 = os.path.exists(w95)
        for s in self._UI_SIZES:
            base = _load(w95 if has_w95 else
                         os.path.join(C.FONT_DIR, "DejaVuSans.ttf"), s)
            alt = None
            if has_w95:
                alt = _load(os.path.join(C.FONT_DIR, "DejaVuSans.ttf"),
                            max(9, s - 2))
                self._fonts[("ui", s)] = PixelFont(base, alt=alt, aa=False,
                                                   alt_aa=False)
                bold = _load(w95 if has_w95 else
                             os.path.join(C.FONT_DIR, "DejaVuSans.ttf"), s)
                bold.set_bold(True)
                altb = _load(os.path.join(C.FONT_DIR, "DejaVuSans-Bold.ttf"),
                             max(9, s - 2))
                altb.set_bold(True)
                self._fonts[("ui_b", s)] = PixelFont(bold, alt=altb, aa=False,
                                                     alt_aa=False)
            else:
                self._fonts[("ui", s)] = PixelFont(base, aa=False)
                b = _load(os.path.join(C.FONT_DIR, "DejaVuSans-Bold.ttf"), s)
                self._fonts[("ui_b", s)] = PixelFont(b, aa=False)

        serif = "DejaVuSerif.ttf"
        serif_b = "DejaVuSerif-Bold.ttf"
        for s in self._OTHER_SIZES:
            self._fonts[("serif", s)] = PixelFont(
                _load(os.path.join(C.FONT_DIR, serif), s), aa=True)
            self._fonts[("serif_b", s)] = PixelFont(
                _load(os.path.join(C.FONT_DIR, serif_b), s), aa=True)
            self._fonts[("sans", s)] = PixelFont(
                _load(os.path.join(C.FONT_DIR, "DejaVuSans.ttf"), s), aa=True)
            self._fonts[("sans_b", s)] = PixelFont(
                _load(os.path.join(C.FONT_DIR, "DejaVuSans-Bold.ttf"), s), aa=True)
            self._fonts[("mono", s)] = PixelFont(
                _load(os.path.join(C.FONT_DIR, "DejaVuSansMono.ttf"), s), aa=False)
            self._fonts[("mono_b", s)] = PixelFont(
                _load(os.path.join(C.FONT_DIR, "DejaVuSansMono-Bold.ttf"), s)
                if os.path.exists(os.path.join(C.FONT_DIR, "DejaVuSansMono-Bold.ttf"))
                else _load(os.path.join(C.FONT_DIR, "DejaVuSansMono.ttf"), s), aa=False)

    def __getitem__(self, key):
        f = self._fonts.get(key)
        if f is None:
            kind, size = key
            f = self._fonts.get((kind, 16)) or self._fonts[("ui", 15)]
        return f

    def get(self, key):
        return self[key]

    def text(self, txt, color, kind="ui", size=15, bold=False):
        k = (kind + ("_b" if bold else ""), size) if kind in ("ui", "serif",
                                                              "sans", "mono") else (kind, size)
        return self[k].render(txt, True, color)

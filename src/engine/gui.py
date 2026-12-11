"""Motor de GUI "Chicago Pink" — Windows 98 autentico con alma rosa.

Reglas de autenticidad:
- Esquinas rectas y biseles de 2px (nada de border-radius ni sombras difusas).
- Tipografia pixel (W95F) sin antialias en todo el cromo.
- Ventanas con barra de titulo degradada, botones minimizar/maximizar/cerrar.
- Menu de barras funcional con aceleradores subrayados (A&rchivo).
- Scrollbars clasicas con flechas, patron punteado y thumb con gripper.
- Barra de estado con paneles hundidos y grippy.
- Animacion zoom-rect al abrir/cerrar (como Win95/98 en maquinas lentas).
"""
import math
import time as _time

import pygame

from src import config as C
from src.engine.fonts import FontBook  # noqa: F401  (tipo documentado)


# ================================================================ utilidades
def vgrad(surf, rect, top, bottom):
    h = max(1, rect.height)
    for i in range(h):
        t = i / max(1, h - 1)
        col = tuple(int(top[j] + (bottom[j] - top[j]) * t) for j in range(3))
        pygame.draw.line(surf, col, (rect.left, rect.top + i),
                         (rect.right - 1, rect.top + i))


def mix(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def ease_in_out(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def wrap_text(font, text, max_w):
    words = text.split(" ")
    lines, cur = [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if font.size(t)[0] <= max_w:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def trunc(font, text, max_w):
    if font.size(text)[0] <= max_w:
        return text
    while text and font.size(text + "...")[0] > max_w:
        text = text[:-1]
    return text + "..."


def dotted_line(surf, color, start, end, width=1, dash=3, gap=3):
    x1, y1 = start
    x2, y2 = end
    total = math.hypot(x2 - x1, y2 - y1)
    if total <= 0:
        return
    dx, dy = (x2 - x1) / total, (y2 - y1) / total
    d = 0.0
    while d < total:
        e = min(total, d + dash)
        pygame.draw.line(surf, color, (x1 + dx * d, y1 + dy * d),
                         (x1 + dx * e, y1 + dy * e), width)
        d += dash + gap


def paper_shadow(surf, rect, dist=3, alpha=80):
    """Sombra dura 1px para objetos 'fisicos' (papel, notas, sobres)."""
    sh = pygame.Surface((rect.w + dist * 2, rect.h + dist * 2), pygame.SRCALPHA)
    pygame.draw.rect(sh, (40, 10, 24, alpha),
                     (dist, dist, rect.w + dist, rect.h + dist))
    surf.blit(sh, (rect.x - dist, rect.y - dist))


def draw_heart(surf, cx, cy, size, color, width=0):
    pts = []
    s = size / 26.0
    for i in range(48):
        t = 2 * math.pi * i / 48
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * s, cy - y * s + size * 0.08))
    if width:
        pygame.draw.polygon(surf, color, pts, width)
    else:
        pygame.draw.polygon(surf, color, pts)


HEART_PATTERN = [
    "01101100",
    "11111110",
    "11111110",
    "11111110",
    "01111100",
    "00111000",
    "00010000",
]


def pixel_heart(surf, x, y, cell, color, hi=None, outline=None):
    """Corazon chunky estilo bitmap (para HUD y detalles retro)."""
    outline = outline or tuple(max(0, c - 60) for c in color)
    hi = hi or tuple(min(255, c + 70) for c in color)
    rows = len(HEART_PATTERN)
    for r, row in enumerate(HEART_PATTERN):
        for c_, ch_ in enumerate(row):
            if ch_ == "1":
                col = color
                if r == 0 and c_ in (1, 4):
                    col = hi
                if r >= 3:
                    col = mix(color, outline, (r - 2) * 0.18)
                pygame.draw.rect(surf, col, (x + c_ * cell, y + r * cell,
                                             cell, cell))
    # contorno inferior
    pygame.draw.rect(surf, outline, (x, y + rows * cell - cell,
                                     len(HEART_PATTERN[0]) * cell, cell))


# ================================================================ biseles
CH = C.CHROME


def bevel(surf, rect, style="out", size=2, colors=None):
    """Dibuja un bisel Win98 DENTRO de rect.

    estilos: out | in | thin_out | thin_in | groove
    """
    ch = colors or CH
    r = pygame.Rect(rect)
    hl, lt, face, sh, dk = ch["HL"], ch["LT"], ch["FACE"], ch["SH"], ch["DK"]
    if style == "out":
        lines = [(hl, dk), (lt, sh)]
    elif style == "in":
        lines = [(sh, lt), (dk, hl)]
    elif style == "thin_out":
        lines = [(hl, sh)]
    elif style == "thin_in":
        lines = [(sh, hl)]
    elif style == "groove":
        lines = [(sh, hl), (hl, sh)]
    else:
        return
    n = len(lines)
    for i, (tl, br) in enumerate(lines):
        x, y = r.x + i, r.y + i
        w, h = r.w - i * 2, r.h - i * 2
        if w <= 0 or h <= 0:
            break
        pygame.draw.line(surf, tl, (x, y), (x + w - 1, y))          # top
        pygame.draw.line(surf, tl, (x, y), (x, y + h - 1))          # left
        pygame.draw.line(surf, br, (x, y + h - 1), (x + w - 1, y + h - 1))
        pygame.draw.line(surf, br, (x + w - 1, y), (x + w - 1, y + h - 1))
    _ = face


def checker_track(surf, rect, colors=None):
    """Pista de scrollbar con el patron punteado clasico."""
    ch = colors or CH
    surf.fill(ch["FACE"], rect)
    dots = pygame.Surface((2, 2), pygame.SRCALPHA)
    dots.fill(ch["SH"], (0, 0, 1, 1))
    dots.fill(ch["SH"], (1, 1, 1, 1))
    pat = pygame.Surface((max(2, rect.w), max(2, rect.h)), pygame.SRCALPHA)
    for yy in range(0, rect.h, 2):
        for xx in range(0, rect.w, 2):
            pat.blit(dots, (xx, yy))
    surf.blit(pat, rect.topleft)


def tri_up(surf, rect, color):
    cx = rect.centerx
    y0, y1 = rect.y, rect.bottom - 1
    for i in range(rect.h // 2 + 1):
        pygame.draw.line(surf, color, (cx - i, y0 + i), (cx + i, y0 + i))


def tri_down(surf, rect, color):
    cx = rect.centerx
    y0, y1 = rect.bottom - 1, rect.y
    for i in range(rect.h // 2 + 1):
        pygame.draw.line(surf, color, (cx - i, y0 - i), (cx + i, y0 - i))
    _ = y1


def tri_right(surf, rect, color):
    cy = rect.centery
    x0 = rect.x
    for i in range(rect.w // 2 + 1):
        pygame.draw.line(surf, color, (x0 + i, cy - i), (x0 + i, cy + i))


# ================================================================ texto con &
def parse_accel(label):
    """'A&rchivo' -> ('Archivo', 1).  '&&' -> '&' literal."""
    if "&" not in label:
        return label, -1
    out = []
    idx = -1
    i = 0
    while i < len(label):
        ch = label[i]
        if ch == "&":
            if i + 1 < len(label):
                if label[i + 1] == "&":
                    out.append("&")
                else:
                    out.append(label[i + 1])
                    idx = len(out) - 1
                i += 2
                continue
            i += 1          # & al final: se ignora
        else:
            out.append(ch)
            i += 1
    return "".join(out), idx


def render_accel(font, label, color):
    """Renderiza texto subrayando el acelerador (&X).

    El subrayado va 1px por DEBAJO del ascenso real de la fuente para no
    tocar la base de las letras (diagnostico visual 4x).
    """
    clean, idx = parse_accel(label)
    surf = font.render(clean, True, color)
    if idx >= 0:
        x0 = font.size(clean[:idx])[0]
        wch = font.size(clean[idx])[0]
        y = min(surf.get_height() - 1, font.get_ascent() + 1)
        pygame.draw.line(surf, color, (x0, y), (x0 + max(1, wch - 1) - 1, y))
    return surf


# ================================================================ widgets
def push_button(surf, rect, label, fonts, state="normal", default=False,
                text_color=None, kind="ui", size=15, bold=True,
                colors=None, text_align="center", icon=None):
    """Boton clasico Win98. state: normal | pressed | disabled."""
    ch = colors or CH
    r = pygame.Rect(rect)
    pygame.draw.rect(surf, ch["FACE"], r)
    if state == "pressed":
        bevel(surf, r, "in", 1)
        bevel(surf, r.inflate(-1, -1), "thin_in")
        off = 1
    else:
        bevel(surf, r, "out", 1)
        bevel(surf, r.inflate(-1, -1), "thin_out")
        if default:
            pygame.draw.rect(surf, ch["DK"], r.inflate(2, 2), 1)
        off = 0
    col = text_color or C.TEXT_DARK
    if state == "disabled":
        col = mix(C.TEXT_DARK, ch["FACE"], 0.65)
    f = fonts[(kind + ("_b" if bold else ""), size)]
    t = render_accel(f, label, col)
    if icon is not None:
        ix, iy = r.x + 8 + off, r.y + (r.h - icon.get_height()) // 2 + off
        surf.blit(icon, (ix, iy))
        surf.blit(t, (ix + icon.get_width() + 5,
                      r.y + (r.h - t.get_height()) // 2 + off))
    elif text_align == "center":
        surf.blit(t, (r.centerx - t.get_width() // 2 + off,
                      r.centery - t.get_height() // 2 + off))
    else:
        surf.blit(t, (r.x + 8 + off, r.centery - t.get_height() // 2 + off))


def sunken_field(surf, rect, colors=None, fill=(255, 255, 255)):
    ch = colors or CH
    pygame.draw.rect(surf, fill, rect)
    bevel(surf, rect, "in", 2, colors=ch)


def check_box(surf, rect, checked, colors=None, focused=False):
    ch = colors or CH
    r = pygame.Rect(rect.x, rect.y, 13, 13)
    pygame.draw.rect(surf, (255, 255, 255), r)
    bevel(surf, r, "in", 1, colors=ch)
    pygame.draw.rect(surf, mix(ch["SH"], ch["FACE"], 0.4), r, 1)
    if checked:
        c = (196, 40, 100)
        x, y = r.x + 2, r.y + 2
        for i in range(3):
            pygame.draw.line(surf, c, (x + i, y + i + 1), (x + i, y + i + 1))
        for i in range(5):
            pygame.draw.line(surf, c, (x + 3 + i - 1, y + 5 - i + 1),
                             (x + 3 + i - 1, y + 5 - i + 1))
        pygame.draw.line(surf, c, (x + 2, y + 6), (x + 2, y + 6))
        pygame.draw.line(surf, c, (x + 1, y + 7), (x + 1, y + 7))
        pygame.draw.line(surf, c, (x, y + 8), (x, y + 8))
    if focused:
        pygame.draw.rect(surf, ch["DK"], r.inflate(3, 3), 1)


def radio_box(surf, cx, cy, checked, colors=None):
    ch = colors or CH
    pygame.draw.circle(surf, (255, 255, 255), (cx, cy), 6)
    pygame.draw.circle(surf, ch["SH"], (cx, cy), 6)
    pygame.draw.circle(surf, ch["DK"], (cx, cy), 5, 1)
    if checked:
        pygame.draw.circle(surf, (196, 40, 100), (cx, cy), 3)


def progress_blocks(surf, rect, frac, colors=None, dark=False, segs=24):
    """Barra de progreso segmentada estilo Win95/98."""
    ch = colors or CH
    r = pygame.Rect(rect)
    if dark:
        pygame.draw.rect(surf, (30, 26, 34), r)
        pygame.draw.rect(surf, (140, 90, 120), r, 1)
        fg, track = (255, 120, 175), (44, 36, 48)
    else:
        pygame.draw.rect(surf, ch["LT"], r)
        bevel(surf, r, "in", 1)
        fg, track = (222, 42, 110), ch["LT"]
    _ = track
    inner = r.inflate(-4, -4)
    if inner.w <= 0:
        return
    seg_w = inner.w / segs
    lit = int(round(frac * segs))
    for i in range(segs):
        if i >= lit:
            break
        x = inner.x + i * seg_w
        pygame.draw.rect(surf, fg, (int(x), inner.y, max(1, int(seg_w) - 2),
                                    inner.h))


# ================================================================ scrollbar
class VScroll:
    """Scrollbar vertical clasica. pos en pixels de contenido."""

    ARROW = 17

    def __init__(self):
        self.total = 0
        self.visible = 0
        self.pos = 0.0
        self._drag = False

    def set_metrics(self, total, visible):
        self.total = max(0, total)
        self.visible = max(1, visible)
        self.clamp()

    def clamp(self):
        self.pos = max(0.0, min(self.pos, max(0.0, self.total - self.visible)))

    def max_pos(self):
        return max(0.0, self.total - self.visible)

    def line_step(self):
        return 30.0

    def _thumb(self, rect):
        track = pygame.Rect(rect.x, rect.y + self.ARROW, rect.w,
                            rect.h - self.ARROW * 2)
        if self.total <= self.visible:
            return track, track
        frac = self.visible / self.total
        th = max(18, int(track.h * frac))
        ty = track.y + int((track.h - th) * (self.pos / self.max_pos()))
        return track, pygame.Rect(track.x, ty, track.w, th)

    def handle_event(self, e, rect):
        if self.total <= self.visible:
            return False
        if e.type == pygame.MOUSEWHEEL:
            self.pos -= e.y * self.line_step() * 1.6
            self.clamp()
            return True
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            up = pygame.Rect(rect.x, rect.y, rect.w, self.ARROW)
            dn = pygame.Rect(rect.x, rect.bottom - self.ARROW, rect.w, self.ARROW)
            track, thumb = self._thumb(rect)
            if up.collidepoint(e.pos):
                self.pos -= self.line_step()
                self.clamp()
                return True
            if dn.collidepoint(e.pos):
                self.pos += self.line_step()
                self.clamp()
                return True
            if thumb.collidepoint(e.pos):
                self._drag = True
                self._drag_y = e.pos[1]
                self._drag_pos = self.pos
                return True
            if track.collidepoint(e.pos):
                page = self.visible * 0.85
                self.pos += -page if e.pos[1] < thumb.y else page
                self.clamp()
                return True
        if e.type == pygame.MOUSEBUTTONUP:
            self._drag = False
        if e.type == pygame.MOUSEMOTION and self._drag:
            track, thumb = self._thumb(rect)
            dy = e.pos[1] - self._drag_y
            span = max(1.0, track.h - thumb.h)
            self.pos = self._drag_pos + dy / span * self.max_pos()
            self.clamp()
            return True
        return False

    def draw(self, surf, rect, colors=None):
        ch = colors or CH
        pygame.draw.rect(surf, ch["LT"], rect)
        up = pygame.Rect(rect.x, rect.y, rect.w, self.ARROW)
        dn = pygame.Rect(rect.x, rect.bottom - self.ARROW, rect.w, self.ARROW)
        for b, up_flag in ((up, True), (dn, False)):
            pygame.draw.rect(surf, ch["FACE"], b)
            bevel(surf, b, "out", 1)
            tri = b.inflate(-5, -6)
            (tri_up if up_flag else tri_down)(surf, tri, ch["DK"])
        track, thumb = self._thumb(rect)
        checker_track(surf, track, colors)
        if self.total > self.visible:
            pygame.draw.rect(surf, ch["FACE"], thumb)
            bevel(surf, thumb, "out", 1)
            # gripper
            gy = thumb.centery
            for gx in range(thumb.centerx - 4, thumb.centerx + 5, 4):
                pygame.draw.line(surf, ch["DK"], (gx, gy - 3), (gx, gy + 3))
                pygame.draw.line(surf, ch["HL"], (gx + 1, gy - 3), (gx + 1, gy + 3))


# ================================================================ menus
class MenuState:
    """Estado global del menu desplegado (una ventana a la vez)."""

    def __init__(self):
        self.win = None
        self.index = -1
        self.hover_item = -1
        self.open_pos = (0, 0)

    @property
    def open(self):
        return self.win is not None

    def close(self):
        self.win = None
        self.index = -1
        self.hover_item = -1


def _menu_item_height(it):
    if it is None:
        return 7
    return 22


def measure_menu(fonts, items):
    f = fonts[("ui", 15)]
    w = 0
    for it in items:
        if it is None:
            continue
        label = it[0]
        clean, _ = parse_accel(label)
        w = max(w, f.size(clean)[0] + 56)
    w = max(w, 130)
    h = sum(_menu_item_height(it) for it in items) + 6
    return w, h


def draw_menu_panel(surf, fonts, rect, items, hover, colors=None):
    ch = colors or CH
    pygame.draw.rect(surf, ch["FACE"], rect)
    bevel(surf, rect, "out", 1)
    pygame.draw.rect(surf, ch["DK"], rect.inflate(-2, -2), 1)
    f = fonts[("ui", 15)]
    y = rect.y + 3
    for i, it in enumerate(items):
        h = _menu_item_height(it)
        if it is None:
            groove = pygame.Rect(rect.x + 4, y + 2, rect.w - 8, 2)
            bevel(surf, groove, "groove")
            y += h
            continue
        label, action = it[0], it[1]
        opts = it[2] if len(it) > 2 else {}
        disabled = opts.get("disabled", False)
        checked = opts.get("checked", False)
        if callable(checked):
            try:
                checked = checked()
            except Exception:
                checked = False
        row = pygame.Rect(rect.x + 3, y, rect.w - 6, h)
        clean, _ = parse_accel(label)
        if i == hover and not disabled:
            pygame.draw.rect(surf, C.SEL_BG, row)
            col = C.SEL_TEXT
        else:
            col = mix(C.TEXT_DARK, ch["FACE"], 0.55) if disabled else C.TEXT_DARK
        # check
        if checked:
            c = C.SEL_TEXT if i == hover and not disabled else (196, 40, 100)
            bx, by = row.x + 6, row.centery
            pygame.draw.line(surf, c, (bx, by - 1), (bx + 2, by + 1), 2)
            pygame.draw.line(surf, c, (bx + 2, by + 1), (bx + 6, by - 5), 2)
        t = render_accel(f, label, col)
        surf.blit(t, (row.x + 22, row.centery - t.get_height() // 2))
        y += h
    _ = action


# ================================================================ tooltips
class Tooltips:
    def __init__(self):
        self.text = None
        self.anchor = None
        self.t = 0.0

    def request(self, text, rect):
        if self.anchor != rect or self.text != text:
            self.text, self.anchor = text, rect
            self.t = 0.0

    def clear(self):
        self.text, self.anchor, self.t = None, None, 0.0

    def update(self, dt):
        if self.text:
            self.t += dt

    def draw(self, surf, fonts):
        if not self.text or self.t < 0.45:
            return
        f = fonts[("ui", 13)]
        pad = 4
        t = f.render(self.text, True, C.TOOLTIP_TEXT)
        w, h = t.get_width() + pad * 2 + 2, t.get_height() + pad * 2 - 1
        x = self.anchor.centerx - w // 2
        y = self.anchor.y - h - 4
        if y < 4:
            y = self.anchor.bottom + 4
        x = max(4, min(x, C.VW - w - 4))
        r = pygame.Rect(x, y, w, h)
        pygame.draw.rect(surf, C.TOOLTIP_BG, r)
        pygame.draw.rect(surf, (10, 10, 10), r, 1)
        surf.blit(t, (r.x + pad, r.y + pad - 1))


# ================================================================ toasts
class Toast:
    def __init__(self, title, body, icon=None, dur=3.6):
        self.title = title
        self.body = body
        self.icon = icon
        self.t = 0.0
        self.dur = dur


class Toasts:
    """Notificaciones esquina inferior-derecha, estilo globo clasico."""

    W = 286
    H = 66

    def __init__(self, sound=None):
        self.items = []
        self.sound = sound

    def show(self, title, body, icon=None, dur=3.6):
        self.items.append(Toast(title, body, icon, dur))
        if len(self.items) > 3:
            self.items.pop(0)
        if self.sound:
            self.sound.play("notify")

    def update(self, dt):
        for t in self.items:
            t.t += dt
        self.items = [t for t in self.items if t.t < t.dur]

    def draw(self, surf, fonts, icons=None):
        x = C.VW - self.W - 10
        y = C.VH - C.TASKBAR_H - self.H - 8
        for t in self.items:
            a = 1.0
            if t.t < 0.18:
                slide = ease_out(t.t / 0.18)
                x_off = int((1 - slide) * (self.W + 16))
                a = slide
            elif t.dur - t.t < 0.30:
                a = (t.dur - t.t) / 0.30
            panel = pygame.Surface((self.W, self.H), pygame.SRCALPHA)
            pygame.draw.rect(panel, (*C.CHROME["FACE"], int(255 * a)),
                             panel.get_rect())
            panel.fill((*C.CHROME["FACE"], int(255 * a)))
            head = pygame.Rect(0, 0, self.W, 20)
            vgrad(panel, head, (*C.TITLE_A_TOP, int(255 * a)),
                  (*C.TITLE_A_BOT, int(255 * a)))
            pygame.draw.rect(panel, (*C.CHROME["FRAME"], int(255 * a)),
                             panel.get_rect(), 1)
            ft = fonts[("ui_b", 13)]
            tt = ft.render(t.title, True, (255, 255, 255))
            tt.set_alpha(int(255 * a))
            panel.blit(tt, (7, 4))
            fb = fonts[("ui", 13)]
            lines = wrap_text(fb, t.body, self.W - 66)[:2]
            yy = 26
            for ln in lines:
                s = fb.render(ln, True, C.TEXT_DARK)
                s.set_alpha(int(255 * a))
                panel.blit(s, (46, yy))
                yy += 16
            if t.icon and icons and icons.get(t.icon):
                ic = icons[t.icon]
                if ic.get_width() > 32:
                    ic = pygame.transform.scale(ic, (32, 32))
                ic = ic.copy()
                ic.set_alpha(int(255 * a))
                panel.blit(ic, (8, 27))
            surf.blit(panel, (x + x_off if t.t < 0.18 else x, y))
            y -= self.H + 8


# ================================================================ app body
class AppBody:
    """Contrato de un cuerpo de app.

    Atributos opcionales:
      menus  : [(label, items)] con items None| (label, action) | (label, action, opts)
      status : [str] paneles de la barra de estado (se leen cada frame)
    Callbacks opcionales:
      on_menu(action), on_close()
    """

    def __init__(self, app):
        self.app = app
        self.menus = []
        self.status = []

    @property
    def fonts(self):
        return self.app.fonts

    @property
    def images(self):
        return self.app.images

    def sfx(self, name, vol=1.0):
        snd = getattr(self.app, "sound", None)
        if snd is not None:
            snd.play(name, vol)

    def on_menu(self, action):
        pass

    def on_close(self):
        pass

    def update(self, dt):
        pass

    def handle_event(self, e, rect):
        return False

    def draw(self, surf, fonts, rect, focused):
        raise NotImplementedError


# ================================================================ ventana
class UIWindow:
    TITLE_H = 26
    MENU_H = 21
    STATUS_H = 21
    BTN_W, BTN_H = 21, 18

    def __init__(self, app_id, title, rect, body, theme=None, icon=None,
                 resizable=True, dialog=False, min_size=(320, 220)):
        self.app_id = app_id
        self.title = title
        self.body = body
        self.theme = theme or C.theme_for(app_id)
        self.icon = icon
        self.dialog = dialog
        self.resizable = resizable and not dialog
        self.min_size = min_size
        self.dragging = False
        self.drag_off = (0, 0)
        self.resizing = False
        self.minimized = False
        self.maximized = False
        self.restore_rect = None
        self.menu_open = -1
        self._btns = {}
        self._set_rect(rect)

    # -------------------------------------------------- geometria
    def _set_rect(self, rect):
        self.rect = pygame.Rect(rect)
        w, h = self.min_size
        if self.rect.w < w:
            self.rect.w = w
        if self.rect.h < h:
            self.rect.h = h

    def menu_rect(self):
        y = self.rect.y + 2 + self.TITLE_H
        return pygame.Rect(self.rect.x + 2, y, self.rect.w - 4, self.MENU_H)

    def status_rect(self):
        return pygame.Rect(self.rect.x + 2, self.rect.bottom - 3 - self.STATUS_H,
                           self.rect.w - 4, self.STATUS_H)

    def body_rect(self):
        top = self.rect.y + 2 + self.TITLE_H
        if self.body.menus:
            top += self.MENU_H
        bottom = self.rect.bottom - 3
        if getattr(self.body, "status", None) or self.resizable:
            bottom -= self.STATUS_H
        return pygame.Rect(self.rect.x + 5, top + 3,
                           self.rect.w - 10, bottom - top - 6)

    def has_status(self):
        return bool(getattr(self.body, "status", None))

    # -------------------------------------------------- botones de titulo
    def _layout_buttons(self):
        r = self.rect
        y = r.y + 4
        x = r.right - 6 - self.BTN_W
        self._btns = {}
        if not self.dialog:
            self._btns["close"] = pygame.Rect(x, y, self.BTN_W, self.BTN_H)
            x -= self.BTN_W + 2
            self._btns["max"] = pygame.Rect(x, y, self.BTN_W, self.BTN_H)
            x -= self.BTN_W + 2
            self._btns["min"] = pygame.Rect(x, y, self.BTN_W, self.BTN_H)
        else:
            self._btns["close"] = pygame.Rect(x, y, self.BTN_W + 2, self.BTN_H)

    def _draw_sys_button(self, surf, r, glyph, pressed=False):
        ch = C.CHROME
        pygame.draw.rect(surf, ch["FACE"], r)
        bevel(surf, r, "in" if pressed else "out", 1)
        c = ch["DK"]
        cx, cy = r.centerx, r.centery
        if glyph == "min":
            pygame.draw.rect(surf, c, (cx - 5, cy + 3, 10, 2))
        elif glyph == "max":
            pygame.draw.rect(surf, c, (cx - 5, cy - 4, 11, 9))
            pygame.draw.rect(surf, c, (cx - 5, cy - 4, 11, 2))
            pygame.draw.rect(surf, ch["FACE"], (cx - 4, cy - 1, 9, 2))
        elif glyph == "restore":
            pygame.draw.rect(surf, c, (cx - 5, cy - 5, 8, 7))
            pygame.draw.rect(surf, ch["FACE"], (cx - 4, cy - 4, 6, 2))
            pygame.draw.rect(surf, c, (cx - 1, cy - 1, 7, 6))
            pygame.draw.rect(surf, ch["FACE"], (cx, cy, 5, 2))
        elif glyph == "close":
            # X gruesa de 9x9 (dos diagonales completas)
            for i in range(9):
                x = cx - 4 + i
                pygame.draw.rect(surf, c, (x, cy - 4 + i, 2, 2))
                pygame.draw.rect(surf, c, (x, cy + 4 - i, 2, 2))

    # -------------------------------------------------- dibujo
    def _draw_titlebar(self, surf, fonts, focused):
        r = self.rect
        bar = pygame.Rect(r.x + 2, r.y + 2, r.w - 4, self.TITLE_H)
        if focused:
            top, bot, txt = C.TITLE_A_TOP, C.TITLE_A_BOT, C.TITLE_TEXT_A
        else:
            top, bot, txt = C.TITLE_I_TOP, C.TITLE_I_BOT, C.TITLE_TEXT_I
        vgrad(surf, bar, top, bot)
        pygame.draw.line(surf, C.CHROME["SH"], (bar.x, bar.bottom - 1),
                         (bar.right - 1, bar.bottom - 1))
        f = fonts[("ui_b", 15)]
        t = f.render(self.title, True, txt)
        x = bar.x + 5
        if self.icon is not None:
            try:
                ic = self.icon
                if ic.get_width() != 16:
                    ic = pygame.transform.scale(ic, (16, 16))
                surf.blit(ic, (bar.x + 4, bar.y + (bar.h - 16) // 2))
                x = bar.x + 24
            except Exception:
                pass
        surf.blit(t, (x, bar.centery - t.get_height() // 2))

    def _draw_menubar(self, surf, fonts, menu_state, mouse_pos):
        mr = self.menu_rect()
        ch = C.CHROME
        pygame.draw.rect(surf, ch["LT"], mr)
        pygame.draw.line(surf, ch["SH"], (mr.x, mr.bottom - 1),
                         (mr.right - 1, mr.bottom - 1))
        f = fonts[("ui", 15)]
        x = mr.x + 4
        clip = surf.get_clip()
        surf.set_clip(mr)
        for i, (label, _items) in enumerate(self.body.menus):
            clean, _ = parse_accel(label)
            t = render_accel(f, label, C.TEXT_DARK)
            wr = pygame.Rect(x, mr.y + 2, t.get_width() + 12, mr.h - 5)
            active = (menu_state.open and menu_state.win is self
                      and menu_state.index == i)
            hover = wr.collidepoint(mouse_pos)
            if active:
                pygame.draw.rect(surf, C.SEL_BG, wr)
                surf.blit(render_accel(f, label, C.SEL_TEXT),
                          (wr.x + 6, mr.centery - t.get_height() // 2))
            else:
                if hover and menu_state.open:
                    pygame.draw.rect(surf, mix(ch["HL"], ch["FACE"], 0.5), wr)
                surf.blit(t, (wr.x + 6, mr.centery - t.get_height() // 2))
            x = wr.right + 2
        surf.set_clip(clip)

    def _draw_statusbar(self, surf, fonts):
        sr = self.status_rect()
        ch = C.CHROME
        pygame.draw.rect(surf, ch["FACE"], sr)
        pygame.draw.line(surf, ch["HL"], (sr.x, sr.y), (sr.right - 1, sr.y))
        f = fonts[("ui", 13)]
        # grippy
        gy = sr.centery
        for i in range(3):
            pygame.draw.line(surf, ch["DK"], (sr.x + 2 + i * 3, gy - 3),
                             (sr.x + 2 + i * 3, gy + 3))
            pygame.draw.line(surf, ch["HL"], (sr.x + 3 + i * 3, gy - 3),
                             (sr.x + 3 + i * 3, gy + 3))
        x = sr.x + 14
        panels = list(getattr(self.body, "status", []) or [])
        for p in panels:
            text = p if isinstance(p, str) else str(p)
            t = f.render(text, True, C.TEXT_DARK)
            pr = pygame.Rect(x, sr.y + 3, t.get_width() + 10, sr.h - 6)
            if pr.right > sr.right - 2:
                break
            pygame.draw.rect(surf, ch["LT"], pr)
            bevel(surf, pr, "thin_in")
            surf.blit(t, (pr.x + 5, pr.centery - t.get_height() // 2))
            x = pr.right + 2
        # grip de redimension
        if self.resizable:
            gx, gy2 = sr.right - 4, sr.bottom - 2
            for i in range(3):
                for j in range(3 - i):
                    pygame.draw.line(surf, ch["DK"], (gx - j * 3, gy2 - i * 3),
                                     (gx - j * 3, gy2 - i * 3))
                    pygame.draw.line(surf, ch["HL"], (gx - j * 3 + 1, gy2 - i * 3),
                                     (gx - j * 3 + 1, gy2 - i * 3))

    def draw(self, surf, fonts, focused, menu_state=None, mouse_pos=(0, 0)):
        r = self.rect
        ch = C.CHROME
        pygame.draw.rect(surf, ch["FACE"], r)
        bevel(surf, r, "out", 2)
        self._draw_titlebar(surf, fonts, focused)
        self._layout_buttons()
        for name, rect in self._btns.items():
            glyph = {"min": "min", "close": "close"}.get(name)
            if name == "max":
                glyph = "restore" if self.maximized else "max"
            self._draw_sys_button(surf, rect, glyph)
        ms = menu_state or MenuState()
        if self.body.menus:
            self._draw_menubar(surf, fonts, ms, mouse_pos)
        body = self.body_rect()
        inner = body.inflate(4, 4)
        pygame.draw.rect(surf, ch["LT"], inner)
        bevel(surf, inner, "in", 1)
        clip = surf.get_clip()
        surf.set_clip(body)
        self.body.draw(surf, fonts, body, focused)
        surf.set_clip(clip)
        if self.has_status() or self.resizable:
            self._draw_statusbar(surf, fonts)


# ================================================================ dialogos
class DialogBody(AppBody):
    def __init__(self, app, lines, buttons, icon="info", on_action=None,
                 editable=None):
        super().__init__(app)
        self.lines = lines
        self.buttons = buttons
        self.icon_key = icon
        self.on_action_cb = on_action
        self.status = []
        self.result = None
        self.editable = editable          # texto editable (dialogo Ejecutar)
        self.edit_caret = len(editable) if editable is not None else 0
        self._hover_btn = -1
        self._btn_rects = []

    def _buttons_rect(self, rect):
        n = len(self.buttons)
        bw, bh, gap = 92, 26, 8
        total = n * bw + (n - 1) * gap
        x = rect.right - total - 4
        y = rect.bottom - bh - 6
        out = []
        for i in range(n):
            out.append(pygame.Rect(x + i * (bw + gap), y, bw, bh))
        return out

    def handle_event(self, e, rect):
        self._btn_rects = self._buttons_rect(rect)
        if self.editable is not None and e.type == pygame.KEYDOWN:
            import pygame as pg
            if e.key == pg.K_BACKSPACE:
                self.editable = self.editable[:max(0, self.edit_caret - 1)] + \
                    self.editable[self.edit_caret:]
                self.edit_caret = max(0, self.edit_caret - 1)
                return True
            if e.key == pg.K_DELETE:
                self.editable = self.editable[:self.edit_caret] + \
                    self.editable[self.edit_caret + 1:]
                return True
            if e.key == pg.K_LEFT:
                self.edit_caret = max(0, self.edit_caret - 1)
                return True
            if e.key == pg.K_RIGHT:
                self.edit_caret = min(len(self.editable), self.edit_caret + 1)
                return True
            if e.key == pg.K_HOME:
                self.edit_caret = 0
                return True
            if e.key == pg.K_END:
                self.edit_caret = len(self.editable)
                return True
            ch_ = getattr(e, "unicode", "") or ""
            if len(ch_) == 1 and ch_.isprintable() and ch_ != "\r":
                self.editable = (self.editable[:self.edit_caret] + ch_ +
                                 self.editable[self.edit_caret:])
                self.edit_caret += 1
                self.sfx("key")
                return True
        if e.type == pygame.MOUSEMOTION:
            self._hover_btn = -1
            for i, r in enumerate(self._btn_rects):
                if r.collidepoint(e.pos):
                    self._hover_btn = i
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for i, r in enumerate(self._btn_rects):
                if r.collidepoint(e.pos):
                    self._press(i)
                    return True
        return False

    def _press(self, i):
        self.sfx("click")
        label, action = self.buttons[i]
        self.result = action if action is not None else label
        if self.on_action_cb:
            self.on_action_cb(self.result, self)

    # ------------------------------------------------ dibujo
    def draw(self, surf, fonts, rect, focused):
        _ = focused
        ch = C.CHROME
        pygame.draw.rect(surf, ch["FACE"], rect)
        self._btn_rects = self._buttons_rect(rect)
        icon = self.app.images.get(self.icon_key)
        lines = self.lines
        if icon is not None:
            ic = icon
            if ic.get_width() != 34:
                ic = pygame.transform.scale(ic, (34, 34))
            top_y = rect.y + 14
            surf.blit(ic, (rect.x + 16, top_y))
            tx = rect.x + 62
        else:
            tx = rect.x + 14
        f = fonts[("ui", 15)]
        y = rect.y + 16
        for ln in lines:
            surf.blit(f.render(ln, True, C.TEXT_DARK), (tx, y))
            y += 21
        if self.editable is not None:
            field = pygame.Rect(rect.x + 16, y + 8, rect.w - 32, 24)
            pygame.draw.rect(surf, (255, 255, 255), field)
            bevel(surf, field, "in", 2)
            fe = fonts[("ui", 15)]
            surf.blit(fe.render(self.editable + "", True, C.TEXT_DARK),
                      (field.x + 5, field.centery - fe.get_height() // 2))
            # caret
            if int(_time.time() * 2) % 2 == 0:
                cx = field.x + 5 + fe.size(self.editable[:self.edit_caret])[0]
                pygame.draw.rect(surf, (120, 20, 60),
                                 (cx, field.y + 5, 2, field.h - 10))
            for r in self._btn_rects:
                pass
        for i, r in enumerate(self._btn_rects):
            label, _action = self.buttons[i]
            state = "normal"
            push_button(surf, r, label, fonts, state=state,
                        default=(i == 0))


class MessageDialog(UIWindow):
    """Dialogo modal clasico: icono + texto + botones."""

    def __init__(self, app, title, lines, icon="info",
                 buttons=(("Aceptar", "ok"),), on_action=None, editable=None,
                 width=None, sound=None):
        fonts = app.fonts
        f = fonts[("ui", 15)]
        maxw = 0
        for ln in lines:
            maxw = max(maxw, f.size(ln)[0])
        w = width or min(540, max(280, maxw + 150))
        h = 120 + 20 * max(0, len(lines) - 1) + (34 if editable is not None else 0)
        rect = pygame.Rect(0, 0, w, h)
        body = DialogBody(app, lines, list(buttons), icon=icon,
                          on_action=on_action, editable=editable)
        super().__init__("__dialog__", title, rect, body, dialog=True,
                         resizable=False)
        self.center()

    def center(self):
        self.rect.center = (C.VW // 2, (C.VH - C.TASKBAR_H) // 2)


# ================================================================ manager
class WindowManager:
    def __init__(self, sound=None):
        self.windows = []
        self.modal = None
        self.drag_win = None
        self.resize_win = None
        self.sound = sound
        self.menu = MenuState()
        self.anims = []          # rects de zoom al abrir/cerrar

    # -------------------------------------------------- helpers
    @property
    def focused(self):
        real = [w for w in self.windows if not w.minimized]
        if self.modal is not None:
            return self.modal
        return real[-1] if real else None

    def all_taskbar_windows(self):
        return [w for w in self.windows if not w.dialog]

    def focus(self, win):
        if win in self.windows:
            self.windows.remove(win)
            self.windows.append(win)

    def open(self, win, from_rect=None, animate=True):
        if win.dialog:
            self.modal = win
            if not any(w is win for w in self.windows):
                self.windows.append(win)
            if self.sound:
                self.sound.play("ding", 0.7)
            return win
        for w in self.windows:
            if w.app_id == win.app_id and not w.dialog:
                # ya abierta: enfocar (y restaurar si minimizada)
                w.minimized = False
                self.focus(w)
                return w
        self.windows.append(win)
        self.focus(win)
        if animate and from_rect is not None:
            self.anims.append(dict(a=pygame.Rect(from_rect), b=win.rect.copy(),
                                   t=0.0, dur=0.14))
        if self.sound:
            self.sound.play("open")
        return win

    def close(self, win, animate=True):
        if win is None:
            return
        if win is self.modal:
            self.modal = None
        if win in self.windows:
            if win.dialog:
                self.windows.remove(win)
                if self.sound:
                    self.sound.play("close", 0.6)
                return
            self.windows.remove(win)
            if animate:
                self.anims.append(dict(a=win.rect.copy(),
                                       b=pygame.Rect(win.rect.centerx - 20,
                                                     C.VH - C.TASKBAR_H - 10,
                                                     40, 20),
                                       t=0.0, dur=0.12))
            if self.sound:
                self.sound.play("close")
        win.body.on_close()

    def close_app(self, app_id):
        for w in list(self.windows):
            if w.app_id == app_id:
                self.close(w, animate=False)

    def minimize(self, win):
        win.minimized = True
        if self.sound:
            self.sound.play("minimize")

    def toggle_maximize(self, win):
        if win.maximized:
            win.maximized = False
            if win.restore_rect:
                win._set_rect(win.restore_rect)
        else:
            win.restore_rect = win.rect.copy()
            win.maximized = True
            win._set_rect(pygame.Rect(0, 0, C.VW, C.VH - C.TASKBAR_H))
        if self.sound:
            self.sound.play("maximize")

    def message_box(self, app, title, lines, icon="info",
                    buttons=(("Aceptar", "ok"),), on_action=None,
                    editable=None, width=None):
        dlg = MessageDialog(app, title, lines, icon=icon, buttons=buttons,
                            on_action=on_action, editable=editable, width=width)
        self.open(dlg)
        return dlg

    # -------------------------------------------------- update
    def update(self, dt, mouse_pos=(0, 0)):
        for w in self.windows:
            if not w.minimized:
                w.body.update(dt)
        for a in self.anims:
            a["t"] += dt
        self.anims = [a for a in self.anims if a["t"] < a["dur"]]
        # cerrar menu si la ventana desaparece
        if self.menu.open and (self.menu.win not in self.windows
                               or self.menu.win.minimized):
            self.menu.close()
        _ = mouse_pos

    # -------------------------------------------------- menu dropdown
    def _menu_panel_rect(self, win, index):
        fonts = None
        # medir con las fuentes de la app (self.fonts via primera ventana? mejor app)
        app = win.body.app
        fonts = app.fonts
        items = win.body.menus[index][1]
        w, h = measure_menu(fonts, items)
        mr = win.menu_rect()
        x = mr.x + 4
        y = mr.bottom
        return pygame.Rect(x, y, w, h), items

    def _handle_menu(self, e):
        """Eventos cuando hay un menu abierto. True si consumio."""
        if not self.menu.open:
            return False
        win = self.menu.win
        mr = win.menu_rect()
        panel, items = self._menu_panel_rect(win, self.menu.index)
        # hover en otras cabeceras de la misma ventana
        if e.type == pygame.MOUSEMOTION:
            self.menu.hover_item = -1
            if panel.collidepoint(e.pos):
                y = panel.y + 3
                for i, it in enumerate(items):
                    h = _menu_item_height(it)
                    row = pygame.Rect(panel.x + 3, y, panel.w - 6, h)
                    if row.collidepoint(e.pos) and it is not None:
                        self.menu.hover_item = i
                    y += h
                return True
            if mr.collidepoint(e.pos):
                return True
            return False
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if panel.collidepoint(e.pos):
                y = panel.y + 3
                for i, it in enumerate(items):
                    h = _menu_item_height(it)
                    row = pygame.Rect(panel.x + 3, y, panel.w - 6, h)
                    if row.collidepoint(e.pos):
                        if it is None:
                            return True
                        opts = it[2] if len(it) > 2 else {}
                        if opts.get("disabled"):
                            return True
                        action = it[1]
                        self.menu.close()
                        if self.sound:
                            self.sound.play("click")
                        if action == "__close__":
                            self.close(win)
                        else:
                            win.body.on_menu(action)
                        return True
                    y += h
                return True
            # click en otra cabecera de menu
            if mr.collidepoint(e.pos):
                fonts = win.body.app.fonts
                f = fonts[("ui", 15)]
                x = mr.x + 4
                for i, (label, _items) in enumerate(win.body.menus):
                    t = f.size(parse_accel(label)[0])[0]
                    wr = pygame.Rect(x, mr.y + 2, t + 12, mr.h - 5)
                    if wr.collidepoint(e.pos):
                        if i == self.menu.index:
                            self.menu.close()
                            return True
                        self.menu.index = i
                        self.menu.hover_item = -1
                        if self.sound:
                            self.sound.play("menu")
                        return True
                    x = wr.right + 2
                return True
            self.menu.close()
            return False
        return False

    # -------------------------------------------------- eventos
    def handle_event(self, e, mouse_pos=None):
        mouse_pos = mouse_pos or (0, 0)
        # modal: solo el dialogo
        if self.modal is not None:
            if e.type == pygame.MOUSEBUTTONDOWN and \
                    not self.modal.rect.collidepoint(e.pos):
                # clic fuera del modal: el clasico "ding" de Win98
                if self.sound:
                    self.sound.play("ding", 0.5)
                return True
            return self._route_window(self.modal, e, mouse_pos, modal=True)
        if self.menu.open and self._handle_menu(e):
            return True

        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for w in reversed(self.windows):
                if w.minimized:
                    continue
                if w.rect.collidepoint(e.pos):
                    self.focus(w)
                    return self._route_window(w, e, mouse_pos)
            return False
        if e.type == pygame.MOUSEMOTION:
            for w in reversed(self.windows):
                if w.minimized:
                    continue
                if w.rect.collidepoint(e.pos):
                    return self._route_window(w, e, mouse_pos)
            return False
        if e.type in (pygame.MOUSEBUTTONUP, pygame.KEYDOWN, pygame.MOUSEWHEEL):
            f = self.focused
            if f is not None:
                if e.type == pygame.KEYDOWN:
                    if e.key == pygame.K_ESCAPE and not f.dialog:
                        self.close(f)
                        return True
                return f.body.handle_event(e, f.body_rect())
        return False

    def _route_window(self, w, e, mouse_pos, modal=False):
        w._layout_buttons()
        # botones de sistema
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for name, r in w._btns.items():
                if r.collidepoint(e.pos):
                    if name == "close":
                        self.close(w)
                    elif name == "min":
                        self.minimize(w)
                    elif name == "max":
                        self.toggle_maximize(w)
                    return True
            # barra de titulo: arrastrar / doble clic maximiza
            if w.rect.y + 2 <= e.pos[1] <= w.rect.y + 2 + UIWindow.TITLE_H:
                if not w.maximized:
                    w.dragging = True
                    w.drag_off = (e.pos[0] - w.rect.x, e.pos[1] - w.rect.y)
                    self.drag_win = w
                return True
            # cabecera de menus
            if w.body.menus and w.menu_rect().collidepoint(e.pos):
                mr = w.menu_rect()
                f = w.body.app.fonts[("ui", 15)]
                x = mr.x + 4
                for i, (label, _items) in enumerate(w.body.menus):
                    t = f.size(parse_accel(label)[0])[0]
                    wr = pygame.Rect(x, mr.y + 2, t + 12, mr.h - 5)
                    if wr.collidepoint(e.pos):
                        self.menu.win = w
                        self.menu.index = i
                        self.menu.hover_item = -1
                        if self.sound:
                            self.sound.play("menu")
                        return True
                    x = wr.right + 2
                return True
            # grip de redimension
            if w.resizable and not w.maximized:
                grip = pygame.Rect(w.rect.right - 18, w.rect.bottom - 18, 18, 18)
                if grip.collidepoint(e.pos):
                    w.resizing = True
                    self.resize_win = w
                    w._resize_start = (e.pos[0], e.pos[1],
                                       w.rect.w, w.rect.h)
                    return True
        if e.type == pygame.MOUSEBUTTONUP:
            if w.dragging:
                w.dragging = False
                self.drag_win = None
            if w.resizing:
                w.resizing = False
                self.resize_win = None
        if e.type == pygame.MOUSEMOTION:
            if w.dragging and self.drag_win is w and not w.maximized:
                x = e.pos[0] - w.drag_off[0]
                y = e.pos[1] - w.drag_off[1]
                w.rect.topleft = (
                    max(-w.rect.w + 90, min(x, C.VW - 90)),
                    max(0, min(y, C.VH - C.TASKBAR_H - UIWindow.TITLE_H)))
                return True
            if w.resizing and self.resize_win is w and not w.maximized:
                sx, sy, sw, sh = w._resize_start
                nw = max(w.min_size[0], sw + e.pos[0] - sx)
                nh = max(w.min_size[1], sh + e.pos[1] - sy)
                w.rect.w = min(nw, C.VW)
                w.rect.h = min(nh, C.VH - C.TASKBAR_H - w.rect.y)
                return True
        # cuerpo
        br = w.body_rect()
        if e.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEMOTION,
                      pygame.MOUSEBUTTONUP, pygame.MOUSEWHEEL):
            if br.collidepoint(e.pos) or getattr(w.body, "_drag_active", False):
                consumed = w.body.handle_event(e, br)
                if consumed:
                    return True
                return e.type == pygame.MOUSEBUTTONDOWN and br.collidepoint(e.pos)
        elif e.type == pygame.KEYDOWN:
            return w.body.handle_event(e, br)
        return modal

    # -------------------------------------------------- dibujo
    def draw(self, surf, fonts, mouse_pos=(0, 0)):
        for w in self.windows:
            if w.minimized:
                continue
            w.draw(surf, fonts, focused=(w is self.focused),
                   menu_state=self.menu, mouse_pos=mouse_pos)
        # dropdown del menu abierto
        if self.menu.open and self.menu.win in self.windows:
            win = self.menu.win
            panel, items = self._menu_panel_rect(win, self.menu.index)
            draw_menu_panel(surf, fonts, panel, items, self.menu.hover_item)
        # animaciones zoom-rect
        for a in self.anims:
            t = ease_in_out(a["t"] / a["dur"])
            cur = pygame.Rect(a["a"].x + (a["b"].x - a["a"].x) * t,
                              a["a"].y + (a["b"].y - a["a"].y) * t,
                              a["a"].w + (a["b"].w - a["a"].w) * t,
                              a["a"].h + (a["b"].h - a["a"].h) * t)
            pygame.draw.rect(surf, C.CHROME["DK"], cur, 1)
            pygame.draw.rect(surf, (255, 255, 255), cur.inflate(2, 2), 1)

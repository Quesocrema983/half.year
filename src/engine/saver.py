"""Salvapantallas retro de HALF.YEAR.

'6 MESES' + corazon rebotando por la pantalla estilo logo de DVD,
sobre negro profundo, con cambio de rosa en cada rebote y la fecha
de aniversario como subtitulo. Se apaga con cualquier tecla o
movimiento del mouse (el evento lo consume el App, no pasa al
escritorio: comportamiento clasico de salvapantallas).
"""
import math
import random

import pygame

from src import config as C

# rosas del rebote (uno por cada bote, en ciclo)
BOUNCE_COLORS = [
    (255, 120, 175),
    (255, 170, 205),
    (255, 92, 152),
    (255, 205, 228),
    (255, 235, 245),
]

TXT_MAIN = "6 MESES"
TXT_SUB = "12.06.2026  \u2192  12.12.2026"


class Screensaver:
    """Capa de salvapantallas: update(dt) + draw(surf) sobre el frame final."""

    def __init__(self, app):
        self.app = app
        self.active = False
        self.pos = [C.VW / 2, C.VH / 2]
        self.vel = [200.0, 150.0]
        self.t = 0.0
        self.color = BOUNCE_COLORS[0]
        self._bounces = 0

    # -------------------------------------------------- control
    def activate(self):
        self.active = True
        self.t = 0.0
        self._bounces = 0
        self.color = random.choice(BOUNCE_COLORS)
        self.pos = [random.uniform(120, C.VW - 120),
                    random.uniform(90, C.VH - 90)]
        ang = random.uniform(0.3, 0.7) * math.pi   # evita angulos muertos
        sp = 215.0
        self.vel = [math.cos(ang) * sp * random.choice((-1, 1)),
                    math.sin(ang) * sp]

    def dismiss(self):
        self.active = False

    # -------------------------------------------------- bloque movil
    def _block(self, fonts):
        """(ancho, alto) del conjunto corazon + textos que rebota junto."""
        f_main = fonts[("ui_b", 56)]
        f_sub = fonts[("ui", 16)]
        heart = self.app.images.get("heart_big")
        hw = hh = 46
        if heart is not None:
            hw = int(46 * heart.get_width() / heart.get_height())
        mw = f_main.size(TXT_MAIN)[0]
        sw = f_sub.size(TXT_SUB)[0]
        w = max(hw + 18 + mw, sw)
        h = max(hh, f_main.size(TXT_MAIN)[1]) + 10 + f_sub.size(TXT_SUB)[1]
        return w, h

    def update(self, dt):
        if not self.active:
            return
        self.t += dt
        self.pos[0] += self.vel[0] * dt
        self.pos[1] += self.vel[1] * dt
        w, h = self._block(self.app.fonts)
        hit = False
        if self.pos[0] < w / 2:
            self.pos[0] = w / 2
            self.vel[0] = abs(self.vel[0])
            hit = True
        elif self.pos[0] > C.VW - w / 2:
            self.pos[0] = C.VW - w / 2
            self.vel[0] = -abs(self.vel[0])
            hit = True
        if self.pos[1] < h / 2:
            self.pos[1] = h / 2
            self.vel[1] = abs(self.vel[1])
            hit = True
        elif self.pos[1] > C.VH - h / 2:
            self.pos[1] = C.VH - h / 2
            self.vel[1] = -abs(self.vel[1])
            hit = True
        if hit:
            self._bounces += 1
            self.color = BOUNCE_COLORS[self._bounces % len(BOUNCE_COLORS)]

    # -------------------------------------------------- dibujo
    def draw(self, surf):
        if not self.active:
            return
        fonts = self.app.fonts
        surf.fill((10, 2, 8))          # negro rosado profundo

        f_main = fonts[("ui_b", 56)]
        f_sub = fonts[("ui", 16)]
        heart = self.app.images.get("heart_big")

        main = f_main.render(TXT_MAIN, True, self.color)
        main_sh = f_main.render(TXT_MAIN, True, (60, 10, 34))
        sub = f_sub.render(TXT_SUB, True, (150, 96, 120))

        hw = hh = 46
        if heart is not None:
            hh = 46
            hw = int(hh * heart.get_width() / heart.get_height())
            heart_s = pygame.transform.scale(heart, (hw, hh))
        row_w = hw + 18 + main.get_width()
        sub_y = max(hh, main.get_height()) + 10

        cx, cy = self.pos
        x0 = cx - row_w / 2
        y0 = cy - sub_y / 2

        # corazon + titulo con sombra dura
        ty = y0 + (max(hh, main.get_height()) - main.get_height()) / 2
        surf.blit(main_sh, (x0 + hw + 18 + 3, ty + 3))
        surf.blit(main, (x0 + hw + 18, ty))
        if heart is not None:
            hy = y0 + (max(hh, main.get_height()) - hh) / 2
            surf.blit(heart_s, (x0, hy))

        # subtitulo centrado bajo el bloque
        surf.blit(sub, (cx - sub.get_width() / 2, y0 + sub_y))

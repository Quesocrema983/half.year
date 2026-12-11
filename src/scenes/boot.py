"""Arranque autentico: BIOS POST -> DOS -> logo HALF.YEAR -> Bienvenida.

Detalles de epoca: conteo de memoria en KB, deteccion de unidades con
nombres del proyecto, "Press DEL", beeps de bocina, fase DOS con barra
de corazones y dialogo de bienvenida con biseles clasicos.
"""
import math

import pygame

from src import config as C
from src.engine.gui import (bevel, check_box, parse_accel, pixel_heart,
                            push_button, vgrad, wrap_text, draw_heart)

BIOS_LINES = [
    (0.00, "HALF.BIOS (C)2026 Halfyear Software, Inc."),
    (0.15, "Sweetheart x2 Mainboard  ·  BIOS date: 12/12/26"),
    (0.45, None),   # memoria
    (1.55, ""),
    (1.70, "Detecting IDE drives ..."),
    (2.00, "  Primary Master  : LOVE.SYS           6 GB   OK"),
    (2.20, "  Primary Slave   : RECUERDOS.VXD      12 GB  OK"),
    (2.40, "  Secondary Master: PLAYLIST.WAD       6 GB   OK"),
    (2.60, ""),
    (2.70, "Verifying DMI pool data ........"),
    (3.10, "Loading Cupid-IDE driver ... OK"),
    (3.35, "Loading HIMEM.SYS ... OK   (640K reserved for love)"),
]
BIOS_TOTAL = 4.0
DOS_TOTAL = 3.0
LOGO_TOTAL = 3.2

DOS_LINES = [
    (0.00, "HALF-DOS 6.12  [12.12.2026]"),
    (0.25, "C:\\> load AMOR.SYS /v /heart"),
    (0.55, "cargando recuerdos ............... OK"),
    (0.85, "montando RECUERDOS.VXD ........... OK"),
    (1.15, "calibrando mariposas ............. OK"),
    (1.45, "inflando corazon.sys ............. OK"),
    (1.80, None),   # barra
    (2.55, "starting HALF.YEAR ..."),
]

# consejos de la bienvenida (estilo 'tip of the day' de Win98).
# OJO: no revelar ningun easter egg (important, tecleos secretos, 12:14).
WELCOME_TIPS = [
    "las frases rosadas de la carta esconden recuerdos exactos: tocalas.",
    "en Messages.exe hay notas pegadas con cinta adhesiva a los mensajes.",
    "el dia 12 del calendario se puede tocar.",
    "la playlist de Spotify se actualiza cada 6 meses. la nueva lleva 34.",
]


class BootScene:
    def __init__(self, app):
        self.app = app
        self.stage = "bios"
        self.t = 0.0
        self._typed = ""
        self._beeped = False
        self._tip = 0            # consejo visible en la bienvenida

    # ----------------------------------------------------- transiciones
    def set_stage(self, stage):
        self.stage = stage
        self.t = 0.0
        if stage == "logo":
            self.app.sound.play("boot")

    def skip_all(self):
        self.set_stage("welcome")

    def _next(self):
        order = ["bios", "dos", "logo", "welcome"]
        i = order.index(self.stage) if self.stage in order else 0
        self.set_stage(order[min(i + 1, len(order) - 1)])

    # ----------------------------------------------------- ciclo
    def update(self, dt):
        self.t += dt
        if self.stage == "bios":
            if not self._beeped:
                self._beeped = True
                self.app.sound.play("beep")
            if self.t > BIOS_TOTAL:
                self.set_stage("dos")
        elif self.stage == "dos" and self.t > DOS_TOTAL:
            self.set_stage("logo")
        elif self.stage == "logo" and self.t > LOGO_TOTAL:
            self.set_stage("welcome")

    def handle_event(self, e):
        if e.type == pygame.KEYDOWN:
            if self.stage == "welcome":
                if e.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                    self.app.sound.play("click")
                    self.app.switch("desktop")
            else:
                self._next()
        elif e.type == pygame.MOUSEBUTTONDOWN:
            if self.stage == "welcome":
                mx, my = e.pos
                # el boton de consejos NO entra al escritorio: solo rota
                if self._tip_btn_rect().collidepoint((mx, my)):
                    self._tip = (self._tip + 1) % len(WELCOME_TIPS)
                    self.app.sound.play("click", 0.5)
                    return
                btn = self._enter_btn_rect()
                dlg_w = self._welcome_rect()
                if btn.collidepoint((mx, my)):
                    self.app.sound.play("click")
                    self.app.switch("desktop")
                elif dlg_w.collidepoint((mx, my)):
                    self.app.sound.play("click", 0.4)
                    self.app.switch("desktop")
            else:
                self._next()

    # ----------------------------------------------------- dibujo
    def draw(self, surf):
        if self.stage == "bios":
            self._draw_bios(surf)
        elif self.stage == "dos":
            self._draw_dos(surf)
        elif self.stage == "logo":
            self._draw_logo(surf)
        else:
            self._draw_welcome(surf)

    # -------- BIOS
    def _draw_bios(self, surf):
        surf.fill((12, 10, 12))
        f = self.app.fonts[("mono", 15)]
        fg = (198, 198, 198)
        y = 16
        shown = 0
        for start, text in BIOS_LINES:
            if self.t < start:
                break
            shown += 1
            if text is None:
                if self.t < 1.4:
                    n = int(524288 * self.t / 1.4)
                    text = f"Memory Test :  {n}K"
                else:
                    text = "Memory Test :  524288K OK"
            surf.blit(f.render(text, True, fg), (24, y))
            y += 19
        # cursor parpadeante
        if self.t < BIOS_TOTAL and int(self.t * 2.4) % 2 == 0 and shown:
            cw = f.size(" ")[0]
            pygame.draw.rect(surf, fg, (24 + cw, y + 2, 9, 15))
        # insignia pixel (estilo EPA) arriba a la derecha
        bx, by = C.VW - 178, 14
        badge = pygame.Rect(bx, by, 150, 64)
        pygame.draw.rect(surf, (16, 14, 16), badge, 1)
        heart = self.app.images.get("heart")
        if heart is not None:
            surf.blit(heart, (bx + 12, by + 16))
        fb = self.app.fonts[("ui_b", 13)]
        surf.blit(fb.render("HALF", True, (255, 120, 170)),
                  (bx + 52, by + 16))
        surf.blit(fb.render(".YEAR", True, (255, 120, 170)),
                  (bx + 52, by + 32))
        fs = self.app.fonts[("ui", 12)]
        surf.blit(fs.render("energy of love", True, (120, 170, 130)),
                  (bx + 52, by + 48))
        # hints inferiores
        fh = self.app.fonts[("ui", 13)]
        surf.blit(fh.render("Press DEL to enter SETUP", True, fg), (24, C.VH - 40))
        surf.blit(fh.render("Press any key to skip the butterflies",
                            True, (140, 140, 140)), (24, C.VH - 22))

    # -------- DOS
    def _draw_dos(self, surf):
        surf.fill((10, 10, 12))
        f = self.app.fonts[("mono", 15)]
        fg = (200, 200, 200)
        y = 20
        for start, text in DOS_LINES:
            if self.t < start:
                break
            if text is None:   # barra de corazones
                frac = min(1.0, (self.t - 1.80) / 0.65)
                n = int(frac * 14)
                x = 40
                for i in range(14):
                    if i < n:
                        pixel_heart(surf, x, y + 2, 2, (255, 120, 175),
                                    hi=(255, 200, 225))
                    else:
                        pygame.draw.rect(surf, (60, 50, 60), (x, y + 2, 16, 14))
                    x += 24
                y += 26
                continue
            cursor = ""
            if start >= 2.55 and int(self.t * 3) % 2 == 0:
                cursor = "_"
            surf.blit(f.render(text + cursor, True, fg), (28, y))
            y += 21
        if int(self.t * 3) % 2 == 0 and self.t < 0.5:
            pass

    # -------- logo
    def _cloud(self, surf, x, y, s, alpha):
        c = pygame.Surface((120 * s, 50 * s), pygame.SRCALPHA)
        col = (255, 255, 255, alpha)
        pygame.draw.ellipse(c, col, c.get_rect())
        pygame.draw.ellipse(c, col, (20 * s, 14 * s, 76 * s, 34 * s))
        pygame.draw.ellipse(c, col, (44 * s, 2 * s, 52 * s, 30 * s))
        surf.blit(c, (x, y))

    def _draw_logo(self, surf):
        # cielo rosado con nubes (homenaje al boot de Win98)
        sky = pygame.Surface((C.VW, C.VH))
        for i in range(C.VH):
            t = i / C.VH
            col = (int(232 - 30 * t), int(178 + 8 * t), int(206 - 40 * t))
            pygame.draw.line(sky, col, (0, i), (C.VW, i))
        surf.blit(sky, (0, 0))
        for (x, y, s, a, dy) in ((40, 48, 1.4, 200, 6), (980, 34, 1.7, 230, 4),
                                 (1120, 240, 1.1, 180, 8), (60, 300, 0.9, 160, 10),
                                 (620, 430, 1.2, 90, 12)):
            self._cloud(surf, x - (self.t * 8) % 40, y + dy, s, a)

        t = self.t
        a = min(1.0, t / 0.5)
        heart = self.app.images.get("heart_big")
        if heart is not None:
            img = heart.copy()
            img.set_alpha(int(255 * a))
            surf.blit(img, (C.VW // 2 - img.get_width() // 2, 90))
        fb = self.app.fonts[("ui_b", 48)]
        title = "HALF.YEAR"
        w = fb.size(title)[0]
        sh = fb.render(title, True, (140, 40, 84))
        tt = fb.render(title, True, (255, 255, 255))
        if a < 1:
            sh.set_alpha(int(255 * a))
            tt.set_alpha(int(255 * a))
        surf.blit(sh, (C.VW // 2 - w // 2 + 2, 292))
        surf.blit(tt, (C.VW // 2 - w // 2, 290))
        fs = self.app.fonts[("ui", 16)]
        tag = "the six-month operating system"
        s = fs.render(tag, True, (120, 46, 84))
        s.set_alpha(int(255 * a))
        surf.blit(s, (C.VW // 2 - fs.size(tag)[0] // 2, 354))
        # barra de progreso segmentada abajo (como el boot real)
        bx, by, bw, bh = C.VW // 2 - 150, 520, 300, 18
        pygame.draw.rect(surf, (255, 244, 250), (bx - 2, by - 2, bw + 4, bh + 4))
        pygame.draw.rect(surf, (255, 244, 250), (bx, by, bw, bh))
        pygame.draw.rect(surf, (206, 120, 160), (bx - 2, by - 2, bw + 4, bh + 4), 1)
        # borde hundido
        pygame.draw.line(surf, (150, 84, 122), (bx - 1, by - 1), (bx + bw, by - 1))
        pygame.draw.line(surf, (150, 84, 122), (bx - 1, by - 1), (bx - 1, by + bh))
        pygame.draw.line(surf, (255, 255, 255), (bx - 1, by + bh + 1),
                         (bx + bw, by + bh + 1))
        pygame.draw.line(surf, (255, 255, 255), (bx + bw + 1, by - 1),
                         (bx + bw + 1, by + bh + 1))
        segs = 20
        lit = int(min(1.0, t / (LOGO_TOTAL * 0.8)) * segs)
        for i in range(lit):
            x = bx + 3 + i * ((bw - 6) / segs)
            pygame.draw.rect(surf, (222, 42, 110),
                             (int(x), by + 3, int((bw - 6) / segs) - 2, bh - 6))
        fc = self.app.fonts[("ui", 13)]
        cap = "Copyright (C) 2026 - hecho a mano, con el corazon"
        s2 = fc.render(cap, True, (140, 60, 96))
        s2.set_alpha(int(255 * a))
        surf.blit(s2, (C.VW // 2 - fc.size(cap)[0] // 2, 560))

    # -------- bienvenida
    def _welcome_rect(self):
        return pygame.Rect(C.VW // 2 - 480, 78, 960, 508)

    def _enter_btn_rect(self):
        dlg = self._welcome_rect()
        return pygame.Rect(dlg.right - 190, dlg.bottom - 58, 160, 40)

    def _tip_btn_rect(self):
        dlg = self._welcome_rect()
        tip_r = pygame.Rect(dlg.x + 486, dlg.y + 54, dlg.w - 486 - 52, 300)
        return pygame.Rect(tip_r.right - 148, tip_r.bottom - 38, 140, 28)

    def _draw_welcome(self, surf):
        surf.blit(self.app.images["wallpaper"], (0, 0))
        dlg = self._welcome_rect()
        ch = C.CHROME

        # sombra dura del panel (profundidad estilo Win98)
        sh = pygame.Surface((dlg.w, dlg.h), pygame.SRCALPHA)
        pygame.draw.rect(sh, (60, 16, 38, 90), sh.get_rect())
        surf.blit(sh, (dlg.x + 6, dlg.y + 6))

        # panel principal
        pygame.draw.rect(surf, ch["FRAME"], dlg)
        pygame.draw.rect(surf, ch["FACE"], dlg.inflate(-2, -2))
        bevel(surf, dlg.inflate(-4, -4), "out", 2)

        # barra de titulo
        bar = pygame.Rect(dlg.x + 4, dlg.y + 4, dlg.w - 8, 30)
        vgrad(surf, bar, C.TITLE_A_TOP, C.TITLE_A_BOT)
        pygame.draw.line(surf, ch["SH"], (bar.x, bar.bottom - 1),
                         (bar.right - 1, bar.bottom - 1))
        ft = self.app.fonts[("ui_b", 16)]
        surf.blit(ft.render("Bienvenida de HALF.YEAR", True, (255, 255, 255)),
                  (bar.x + 10, bar.centery - 9))
        heart_ic = self.app.images.get("heart")
        if heart_ic is not None:
            surf.blit(pygame.transform.scale(heart_ic, (20, 20)),
                      (bar.right - 30, bar.y + 5))

        # ---------------- columna izquierda: saludo grande
        lx = dlg.x + 52
        col_w = 380
        heart = self.app.images.get("heart_big")
        if heart is not None:
            pulse = 96 + (5 if math.sin(self.t * 2.6) > 0.35 else 0)
            hh = int(pulse)
            hs = pygame.transform.scale(heart, (hh, hh))
            surf.blit(hs, (lx + (col_w - hh) // 2, dlg.y + 54))

        f_pre = self.app.fonts[("ui", 28)]
        surf.blit(f_pre.render("Welcome back,", True, C.TEXT_MID),
                  (lx, dlg.y + 172))

        # nombre gigante con sombra dura (el pedido: mas grande)
        f_name = self.app.fonts[("ui_b", 56)]
        nm = "Mia"
        wname = f_name.size(nm)[0]
        nx = lx + (col_w - wname) // 2
        surf.blit(f_name.render(nm, True, (255, 214, 232)), (nx + 3, dlg.y + 207 + 3))
        surf.blit(f_name.render(nm, True, (222, 42, 110)), (nx, dlg.y + 207))

        f_sub = self.app.fonts[("ui", 15)]
        lines = ["tu persona favorita preparo algo especial para ti.",
                 "son 6 meses. este sistema operativo es el regalo.",
                 "explora el escritorio con calma: todo esta abierto."]
        y = dlg.y + 312
        for ln in lines:
            surf.blit(f_sub.render(ln, True, C.TEXT_MID), (lx, y))
            y += 22

        # ---------------- columna derecha: consejo del dia
        tip_r = pygame.Rect(dlg.x + 486, dlg.y + 54, dlg.w - 486 - 52, 300)
        pygame.draw.rect(surf, (255, 255, 255), tip_r)
        bevel(surf, tip_r, "in", 2)
        head = pygame.Rect(tip_r.x + 2, tip_r.y + 2, tip_r.w - 4, 26)
        pygame.draw.rect(surf, (255, 244, 176), head)
        pygame.draw.line(surf, (206, 178, 98), (head.x, head.bottom - 1),
                         (head.right - 1, head.bottom - 1))
        fh = self.app.fonts[("ui_b", 13)]
        surf.blit(fh.render("CONSEJO DEL DIA", True, (140, 104, 30)),
                  (head.x + 12, head.y + 6))
        # bombilla pixel
        bx, by = head.right - 24, head.y + 5
        pygame.draw.circle(surf, (255, 224, 120), (bx + 4, by + 4), 4)
        pygame.draw.rect(surf, (150, 110, 40), (bx + 2, by + 8, 5, 3))

        f_tip = self.app.fonts[("serif", 17)]
        text = WELCOME_TIPS[self._tip]
        tlines = wrap_text(f_tip, text, tip_r.w - 56)
        ty = tip_r.y + 66
        for ln in tlines:
            surf.blit(f_tip.render(ln, True, (96, 62, 44)),
                      (tip_r.x + 26, ty))
            ty += 27

        f_num = self.app.fonts[("ui", 12)]
        surf.blit(f_num.render(
            f"consejo {self._tip + 1} de {len(WELCOME_TIPS)}", True,
            (168, 136, 108)), (tip_r.x + 26, tip_r.bottom - 22))
        draw_heart(surf, tip_r.x + 26 + f_num.size(
            f"consejo {self._tip + 1} de {len(WELCOME_TIPS)}")[0] + 16,
            tip_r.bottom - 16, 8, (222, 120, 150))
        push_button(surf, self._tip_btn_rect(), "&Siguiente consejo",
                    self.app.fonts, size=13)

        # ---------------- fila inferior: checkbox + entrar
        check_box(surf, pygame.Rect(dlg.x + 52, dlg.bottom - 46, 13, 13), True)
        f_cb = self.app.fonts[("ui", 14)]
        surf.blit(f_cb.render("Mostrar esta ventana cada vez que arranque",
                              True, C.TEXT_DARK), (dlg.x + 74, dlg.bottom - 47))
        push_button(surf, self._enter_btn_rect(), "&Entrar",
                    self.app.fonts, default=True, size=17)

        # corazon decorativo parpadeante (entre el checkbox y el boton,
        # en zona libre para no tapar nada)
        if math.sin(self.t * 3) > -0.3:
            pixel_heart(surf, dlg.x + 448, dlg.bottom - 44, 3,
                        (255, 120, 175))

        # hint parpadeante bajo el panel
        f_hint = self.app.fonts[("ui", 14)]
        if int(self.t * 1.6) % 2 == 0:
            hint = "pulsa ENTER o toca Entrar para comenzar"
            surf.blit(f_hint.render(hint, True, (255, 232, 242)),
                      (C.VW // 2 - f_hint.size(hint)[0] // 2, dlg.bottom + 18))

"""important — correo de epoca con la invitacion secreta.

Easter egg: nada del sistema lo anuncia; ella descubre el sobre sola.
Al abrirlo suena el clasico "tienes correo".
"""
import math

import pygame

from src import config as C
from src.content import load_important
from src.engine.gui import (AppBody, bevel, draw_heart, ease_out,
                            paper_shadow, push_button)


class MailBody(AppBody):
    def __init__(self, app):
        super().__init__(app)
        self.data = load_important()
        self.opened = False
        self.open_t = 0.0
        self._hover_tb = None
        self._tb_rects = {}
        self.menus = [
            ("&Archivo", [
                ("&Abrir el sobre", "open_env"),
                None,
                ("&Salir", "__close__"),
            ]),
            ("&Edicion", [("&Marcar como leido", "read")]),
            ("A&yuda", [("&Acerca de...", "about")]),
        ]
        self.status = ["bandeja de entrada: 1 mensaje, 1 no leido"]

    def wm(self):
        return self.app.scenes.get("desktop").wm

    def on_menu(self, action):
        if action == "open_env":
            self._open_envelope()
        elif action == "read":
            if not self.opened:
                self._open_envelope()
        elif action == "about":
            self.wm().message_box(
                self.app, "Acerca de",
                ["Correo de HALF.YEAR  ·  version 6.0",
                 "",
                 "hay un archivo sin nada especial.",
                 "de verdad. no hay nada que ver aqui."],
                icon="important", buttons=(("&Aceptar", "ok"),))

    def _open_envelope(self):
        if not self.opened:
            self.opened = True
            self.sfx("mail")
            self.status = ["bandeja de entrada: 1 mensaje, 0 no leidos"]

    def update(self, dt):
        if self.opened:
            self.open_t = min(1.0, self.open_t + dt * 2.2)

    def handle_event(self, e, rect):
        if e.type == pygame.MOUSEMOTION:
            self._hover_tb = None
            for k, r in self._tb_rects.items():
                if r.collidepoint(e.pos):
                    self._hover_tb = k
            return False
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for k in self._tb_rects:
                if self._tb_rects[k].collidepoint(e.pos):
                    self.sfx("click")
                    if k == "reply":
                        self.wm().message_box(
                            self.app, "Responder",
                            ["no hace falta responder:",
                             "el remitente ya sabe lo que sientes."],
                            icon="info", buttons=(("&Aceptar", "ok"),))
                    elif k == "print":
                        self.wm().message_box(
                            self.app, "Imprimir",
                            ["la impresora se niega: dice que este correo",
                             "se tiene que leer en pantalla, con calma."],
                            icon="warn", buttons=(("&Aceptar", "ok"),))
                    else:
                        self.wm().message_box(
                            self.app, "Reenviar",
                            ["reenviado a: nadie mas.",
                             "esta invitacion es solo para dos personas."],
                            icon="info", buttons=(("&Aceptar", "ok"),))
                    return True
            if not self.opened:
                env = self._envelope_rect(rect)
                if env.collidepoint(e.pos):
                    self._open_envelope()
                    return True
        return False

    def _envelope_rect(self, rect):
        env_h = 210
        top = rect.y + 118 + (rect.h - 118 - env_h) // 2 - 6
        return pygame.Rect(rect.centerx - 178, top, 356, env_h)

    # ------------------------------------------------------------ toolbar
    TOOLBAR = ["reply", "forward", "print"]

    def _toolbar(self, surf, fonts, rect):
        tb = pygame.Rect(rect.x, rect.y, rect.w, 30)
        pygame.draw.rect(surf, C.CHROME["FACE"], tb)
        pygame.draw.line(surf, C.CHROME["SH"], (tb.x, tb.bottom - 1),
                         (tb.right, tb.bottom - 1))
        pygame.draw.line(surf, C.CHROME["HL"], (tb.x, tb.y), (tb.right, tb.y))
        f = fonts[("ui", 13)]
        self._tb_rects.clear()
        bx = rect.x + 6
        for key, label in zip(self.TOOLBAR, ("&Responder", "&Reenviar",
                                             "&Imprimir")):
            r = pygame.Rect(bx, tb.y + 3, 108, 24)
            self._tb_rects[key] = r
            if self._hover_tb == key:
                pygame.draw.rect(surf, C.CHROME["LT"], r)
                bevel(surf, r, "thin_out")
            self._tb_icon(surf, r, key)
            t = f.render(label.replace("&", ""), True, (92, 76, 66))
            surf.blit(t, (r.x + 30, r.centery - t.get_height() // 2))
            bx += 114
        sep = pygame.Rect(bx + 2, tb.y + 5, 2, tb.h - 10)
        bevel(surf, sep, "groove")

    def _tb_icon(self, surf, r, key):
        col = (110, 84, 76)
        x, y = r.x + 9, r.y + 4
        if key == "reply":
            for i in range(5):
                pygame.draw.line(surf, col, (x + i, y + 11 - i),
                                 (x + 8 + i, y + 11 - i))
            pygame.draw.line(surf, col, (x + 4, y + 12), (x + 12, y + 12))
            pygame.draw.line(surf, col, (x + 4, y + 12), (x + 4, y + 15))
        elif key == "forward":
            for i in range(5):
                pygame.draw.line(surf, col, (x + 12 - i, y + 11 - i),
                                 (x + 4 - i + 8, y + 11 - i))
            pygame.draw.line(surf, col, (x + 8, y + 12), (x + 12, y + 12))
        elif key == "print":
            pygame.draw.rect(surf, col, (x, y + 6, 14, 7))
            pygame.draw.rect(surf, (255, 255, 255), (x + 3, y + 2, 8, 5))
            pygame.draw.rect(surf, col, (x + 3, y + 2, 8, 5), 1)
            pygame.draw.rect(surf, (255, 255, 255), (x + 3, y + 10, 8, 4))

    def _fields(self, surf, fonts, rect):
        y = rect.y + 34
        f_lab = fonts[("ui", 13)]
        f_val = fonts[("ui_b", 13)]
        for lab, val, bold in (("De:", self.data.get("from", ""), False),
                               ("Para:", self.data.get("to", ""), True),
                               ("Asunto:", self.data.get("subject", ""), True)):
            line = pygame.Rect(rect.x + 8, y, rect.w - 16, 19)
            pygame.draw.rect(surf, (255, 255, 255), line)
            bevel(surf, line, "thin_in")
            surf.blit(f_lab.render(lab, True, (70, 66, 60)), (line.x + 5, y + 3))
            surf.blit((f_val if bold else f_lab).render(val, True, (24, 22, 20)),
                      (line.x + 62, y + 3))
            y += 22
        return y

    # ------------------------------------------------------------ dibujo
    def _envelope(self, surf, fonts, rect, alpha=255):
        _ = fonts
        env = self._envelope_rect(rect)
        card = pygame.Surface((env.w, env.h), pygame.SRCALPHA)
        paper_shadow(surf, env, dist=3, alpha=60)
        pygame.draw.rect(card, (246, 238, 214), card.get_rect())
        pygame.draw.rect(card, (170, 150, 110), card.get_rect(), 2)
        pygame.draw.line(card, (255, 250, 232), (6, 5), (env.w - 8, 5), 2)
        # solapa
        pygame.draw.polygon(card, (238, 228, 198),
                            [(2, 2), (env.w - 2, 2), (env.w // 2, env.h * 0.56)])
        pygame.draw.lines(card, (198, 178, 138), False,
                          [(2, 2), (env.w // 2, env.h * 0.56), (env.w - 2, 2)], 2)
        pygame.draw.line(card, (198, 178, 138), (2, env.h * 0.56),
                         (env.w // 2, env.h * 0.56))
        # borde airmail rojo/azul (par avion) en los bordes superior e inferior
        for i in range(0, env.w - 8, 12):
            col = (196, 74, 84) if (i // 12) % 2 == 0 else (74, 104, 168)
            pygame.draw.rect(card, col, (4 + i, 2, 12, 4))
            pygame.draw.rect(card, col, (4 + i, env.h - 6, 12, 4))
        # sello postal
        stamp = pygame.Rect(env.w - 84, 18, 58, 68)
        pygame.draw.rect(card, (255, 250, 240), stamp)
        for yy in range(stamp.y + 3, stamp.bottom - 2, 6):
            pygame.draw.line(card, (220, 200, 170), (stamp.x + 1, yy),
                             (stamp.x + 4, yy))
            pygame.draw.line(card, (220, 200, 170), (stamp.right - 4, yy),
                             (stamp.right - 1, yy))
        draw_heart(card, stamp.centerx, stamp.centery - 2, 20, (206, 82, 112))
        pygame.draw.rect(card, (206, 82, 112), stamp, 1)
        # matasellos
        pygame.draw.circle(card, (120, 110, 100), (env.w - 124, 62), 24, 2)
        pygame.draw.circle(card, (120, 110, 100), (env.w - 124, 62), 16, 1)
        for i in range(3):
            pygame.draw.arc(card, (120, 110, 100),
                            pygame.Rect(env.w - 188, 46 + i * 8, 56, 16),
                            math.pi * 0.9, math.pi * 1.7, 1)
        # nombre
        f = fonts_serif = self.fonts[("serif_b", 28)]
        t = f.render("Mia", True, (120, 84, 58))
        card.blit(t, t.get_rect(center=(env.w // 2, env.h * 0.74)))
        # sello de lacre
        seal = (env.w // 2, int(env.h * 0.56))
        pygame.draw.circle(card, (146, 38, 42), seal, 26)
        pygame.draw.circle(card, (176, 58, 62), seal, 26, 2)
        pygame.draw.circle(card, (120, 26, 30), seal, 20)
        draw_heart(card, seal[0], seal[1] - 1, 16, (238, 206, 206))
        if alpha < 255:
            card.set_alpha(alpha)
        surf.blit(card, env.topleft)
        return env

    def _letter(self, surf, fonts, rect, alpha=255, rise=0):
        paper = pygame.Rect(rect.centerx - 230, rect.y + 108 + rise, 460,
                            rect.bottom - rect.y - 124)
        if paper.h < 80:
            return
        card = pygame.Surface((paper.w, paper.h), pygame.SRCALPHA)
        paper_shadow(surf, paper, dist=3, alpha=55)
        pygame.draw.rect(card, (252, 246, 228), card.get_rect())
        pygame.draw.rect(card, (188, 170, 140), card.get_rect(), 1)
        # marco dorado doble (invitacion formal)
        pygame.draw.rect(card, (198, 170, 104), card.get_rect().inflate(-12, -12), 2)
        pygame.draw.rect(card, (152, 128, 84), card.get_rect().inflate(-17, -17), 1)
        f_body = fonts[("mono", 13)]
        f_big = fonts[("ui_b", 13)]
        lines = self.data.get("lines", [])
        # alturas por linea (la fecha clave va en grande)
        heights = []
        for ln in lines:
            if ln == "":
                heights.append(11)
            elif ln.startswith("12.12.2026"):
                heights.append(36)
            else:
                heights.append(22)
        total = sum(heights)
        ly = max(24, (paper.h - total) // 2)
        for ln, lh in zip(lines, heights):
            if ln == "":
                ly += lh
                continue
            key = (ln.startswith("dress code")
                   or ln.startswith("lugar") or ln.startswith("servidor")
                   or ln.startswith("canal"))
            if ln.startswith("12.12.2026"):
                # la fecha clave: GRANDE, con corazones a los lados
                f_date = fonts[("serif_b", 24)]
                t = f_date.render(ln, True, (150, 32, 44))
                card.blit(t, t.get_rect(centerx=paper.w // 2, y=ly))
                hw = t.get_width() // 2
                draw_heart(card, paper.w // 2 - hw - 17, ly + 14, 9,
                           (196, 82, 112))
                draw_heart(card, paper.w // 2 + hw + 17, ly + 14, 9,
                           (196, 82, 112))
            else:
                f = f_big if key else f_body
                col = (158, 52, 62) if key else (66, 54, 40)
                t = f.render(ln, True, col)
                card.blit(t, t.get_rect(centerx=paper.w // 2, y=ly))
                if ln.startswith("no llegues tarde"):
                    draw_heart(card, paper.w // 2 + t.get_width() // 2 + 16,
                               ly + 8, 8, (196, 82, 112))
            ly += lh
        # sello de lacre
        sx, sy = paper.w - 40, paper.h - 38
        pygame.draw.circle(card, (146, 38, 42), (sx, sy), 22)
        pygame.draw.circle(card, (176, 58, 62), (sx, sy), 22, 2)
        pygame.draw.circle(card, (120, 26, 30), (sx, sy), 16)
        draw_heart(card, sx, sy - 1, 14, (238, 206, 206))
        if alpha < 255:
            card.set_alpha(alpha)
        surf.blit(card, paper.topleft)

    def draw(self, surf, fonts, rect, focused):
        _ = focused
        pygame.draw.rect(surf, (224, 216, 206), rect)
        self._toolbar(surf, fonts, rect)
        y = self._fields(surf, fonts, rect)
        pygame.draw.line(surf, (176, 172, 164), (rect.x, y + 2),
                         (rect.right, y + 2))

        if not self.opened:
            # fila de "correo nuevo" estilo lista
            row = pygame.Rect(rect.x + 8, y + 6, rect.w - 16, 24)
            if not self.opened:
                pygame.draw.rect(surf, (255, 255, 255), row)
                bevel(surf, row, "thin_in")
                env_ic = self.images.get("important")
                if env_ic is not None:
                    surf.blit(pygame.transform.scale(env_ic, (18, 18)),
                              (row.x + 4, row.y + 3))
                fb = fonts[("ui_b", 13)]
                surf.blit(fb.render("12.12.2026", True, (120, 20, 50)),
                          (row.x + 30, row.y + 5))
                surf.blit(fonts[("ui", 13)].render(
                    "correo nuevo (1 archivo adjunto)", True, (90, 80, 70)),
                    (row.x + 130, row.y + 5))
            self._envelope(surf, fonts, rect)
            f = fonts[("ui", 12)]
            if int(pygame.time.get_ticks() * 0.002) % 2 == 0:
                surf.blit(f.render("toca el sobre para abrirlo", True,
                                   (120, 112, 100)), (rect.x + 12, rect.bottom - 20))
            return

        t = ease_out(self.open_t)
        if t > 0.15:
            # corazoncitos que flotan lentamente detras de la carta
            for i in range(4):
                x = rect.centerx + (i - 1.5) * 86
                speed = 15 + i * 6
                phase = (self.open_t * speed + i * 61) % max(80, rect.h)
                y = rect.bottom - 40 - phase
                h = pygame.Surface((28, 28), pygame.SRCALPHA)
                draw_heart(h, 14, 14, 11, (230, 140, 168, 55))
                surf.blit(h, (int(x) - 14, int(y) - 14))
        if t < 1.0:
            self._envelope(surf, fonts, rect, alpha=int(255 * (1 - t)))
        self._letter(surf, fonts, rect, alpha=int(255 * t),
                     rise=int((1 - t) * 26))

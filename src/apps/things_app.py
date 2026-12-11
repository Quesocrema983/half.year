"""Things.exe — corcho con las cositas que su cerebro guardo."""
import random

import pygame

from src import config as C
from src.content import load_things
from src.engine.gui import (AppBody, bevel, ease_out, paper_shadow,
                            pixel_heart, push_button, wrap_text)


class ThingsBody(AppBody):
    def __init__(self, app):
        super().__init__(app)
        self.things = [t for t in load_things() if t]
        self.order = list(range(len(self.things)))
        random.shuffle(self.order)
        self.pos = 0
        self.anim = 1.0
        self.old_pos = 0
        self._hover_btn = None
        self.menus = [
            ("&Archivo", [("&Cerrar", "__close__")]),
            ("&Ver", [("&Mezclar notas", "shuffle")]),
            ("A&yuda", [("&Acerca de Things...", "about")]),
        ]
        self.status = ["nota 1 de 1", "cositas guardadas sin razon"]

    def wm(self):
        return self.app.scenes.get("desktop").wm

    def on_menu(self, action):
        if action == "shuffle":
            random.shuffle(self.order)
            self.pos = 0
            self.anim = 0.0
            self.sfx("menu")
        elif action == "about":
            self.wm().message_box(
                self.app, "Acerca de Things",
                ["Things de HALF.YEAR  ·  version 6.0",
                 "",
                 "el archivo menos util y mas importante",
                 "del sistema: lo que tu cerebro guardo solo."],
                icon="things", buttons=(("&Aceptar", "ok"),))

    def _next(self):
        if not self.things:
            return
        self.old_pos = self.pos
        self.pos = (self.pos + 1) % len(self.order)
        self.anim = 0.0
        self.sfx("tick")

    def update(self, dt):
        self.anim = min(1.0, self.anim + dt * 4.5)

    def _btns(self, rect):
        return {
            "next": pygame.Rect(rect.right - 118, rect.bottom - 52, 104, 30),
            "shuffle": pygame.Rect(rect.right - 232, rect.bottom - 52, 104, 30),
        }

    def handle_event(self, e, rect):
        btns = self._btns(rect)
        if e.type == pygame.MOUSEMOTION:
            self._hover_btn = None
            for k, r in btns.items():
                if r.collidepoint(e.pos):
                    self._hover_btn = k
            return False
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for k, r in btns.items():
                if r.collidepoint(e.pos):
                    if k == "next":
                        self._next()
                    else:
                        random.shuffle(self.order)
                        self.pos = 0
                        self.anim = 0.0
                        self.sfx("menu")
                    return True
            card = pygame.Rect(rect.x + 50, rect.y + 46, rect.w - 100,
                               rect.h - 118)
            if card.collidepoint(e.pos):
                self._next()
                return True
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_RIGHT, pygame.K_SPACE):
            self._next()
            return True
        return False

    def _card_surface(self, text, w, h, fonts):
        card = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(card, (255, 238, 150), card.get_rect())
        pygame.draw.rect(card, (214, 184, 84), card.get_rect(), 2)
        pygame.draw.line(card, (255, 248, 190), (8, 6), (w - 10, 6), 2)
        # doblez esquina
        pygame.draw.polygon(card, (238, 208, 104),
                            [(w - 30, h), (w, h - 30), (w, h)])
        # cinta
        tape = pygame.Rect(w // 2 - 40, -7, 80, 18)
        pygame.draw.rect(card, (235, 235, 235), tape)
        pygame.draw.rect(card, (205, 205, 205), tape, 1)
        # texto
        f = fonts[("serif", 18)]
        lines = wrap_text(f, text, w - 60)
        total = len(lines) * 26
        y = max(24, (h - total) // 2 - 4)
        for ln in lines:
            t = f.render(ln, True, (86, 62, 24))
            card.blit(t, t.get_rect(midtop=(w // 2, y)))
            y += 26
        hp = self.images.get("heart_taskbar")
        if hp is not None:
            card.blit(hp, (w - 34, 18))
        return card

    def draw(self, surf, fonts, rect, focused):
        _ = focused
        # corcho
        pygame.draw.rect(surf, (186, 146, 96), rect)
        rnd = random.Random(11)
        for _ in range(700):
            x = rnd.randrange(rect.w)
            y = rnd.randrange(rect.h)
            c = rnd.choice([(172, 132, 84), (200, 160, 108), (160, 120, 76)])
            pygame.draw.circle(surf, c, (rect.x + x, rect.y + y),
                               rnd.choice((1, 1, 2)))
        # marco de madera
        pygame.draw.rect(surf, (122, 84, 48), rect, 8)
        pygame.draw.rect(surf, (156, 112, 66), rect, 4)
        pygame.draw.rect(surf, (96, 64, 36), rect, 2)

        f_small = fonts[("ui", 13)]
        surf.blit(f_small.render("cositas que guarde sin razon", True,
                                 (92, 64, 34)), (rect.x + 18, rect.y + 10))
        pixel_heart(surf, rect.right - 32, rect.y + 12, 2, (150, 70, 60))

        if not self.things:
            f = fonts[("serif", 16)]
            t = f.render("(tus cositas llegan pronto)", True, (110, 80, 50))
            surf.blit(t, t.get_rect(center=(rect.centerx, rect.centery)))
            self.status = ["sin notas", "cositas guardadas sin razon"]
            return

        cw, ch = rect.w - 110, rect.h - 124
        t = ease_out(self.anim)
        if t < 1.0:
            old_text = self.things[self.order[self.old_pos]]
            old = self._card_surface(old_text, cw, ch, fonts)
            old = pygame.transform.rotate(old, -1.5)
            old.set_alpha(int(220 * (1 - t)))
            surf.blit(old, old.get_rect(center=(rect.centerx - int(26 * t),
                                                rect.centery - 6)))
        text = self.things[self.order[self.pos]]
        card = self._card_surface(text, cw, ch, fonts)
        card = pygame.transform.rotate(card, -1.5)
        if t < 1.0:
            card.set_alpha(int(255 * t))
            surf.blit(card, card.get_rect(
                center=(rect.centerx + int(30 * (1 - t)), rect.centery - 6)))
        else:
            card_r = pygame.Rect(rect.centerx - cw // 2, rect.centery - ch // 2 - 6,
                                 cw, ch)
            paper_shadow(surf, card_r, dist=3, alpha=90)
            surf.blit(card, card.get_rect(center=(rect.centerx, rect.centery - 6)))

        f_cnt = fonts[("ui", 13)]
        cnt = f"nota {self.pos + 1} / {len(self.order)}"
        surf.blit(f_cnt.render(cnt, True, (100, 70, 40)),
                  (rect.x + 18, rect.bottom - 42))

        btns = self._btns(rect)
        push_button(surf, btns["shuffle"], "&Mezclar", fonts,
                    state="pressed" if self._hover_btn == "shuffle" else "normal")
        push_button(surf, btns["next"], "&Otra nota >", fonts,
                    state="pressed" if self._hover_btn == "next" else "normal",
                    default=True)

        self.status = [f"nota {self.pos + 1} de {len(self.order)}",
                       "cositas guardadas sin razon"]

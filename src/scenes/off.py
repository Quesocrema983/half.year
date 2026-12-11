"""Pantalla de apagado: el clasico naranja sobre negro, version amor."""
import math

import pygame

from src import config as C
from src.engine.gui import pixel_heart


class OffScene:
    def __init__(self, app):
        self.app = app
        self.t = 0.0

    def on_enter(self):
        self.t = 0.0
        self.app.sound.play("shutdown")

    def update(self, dt):
        self.t += dt

    def handle_event(self, e):
        if e.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN) and self.t > 1.2:
            self.app.switch("boot")

    def draw(self, surf):
        surf.fill((8, 6, 8))
        f = self.app.fonts[("ui_b", 26)]
        t1 = "Ahora puede apagar el equipo con seguridad."
        w = f.size(t1)[0]
        surf.blit(f.render(t1, True, (255, 176, 80)),
                  (C.VW // 2 - w // 2, C.VH // 2 - 100))
        f2 = self.app.fonts[("ui", 16)]
        t2 = "(lo nuestro, mejor no lo apagues nunca)"
        w2 = f2.size(t2)[0]
        surf.blit(f2.render(t2, True, (255, 120, 175)),
                  (C.VW // 2 - w2 // 2, C.VH // 2 - 46))
        if math.sin(self.t * 2.2) > -0.2:
            pixel_heart(surf, C.VW // 2 - 20, C.VH // 2 + 6, 5,
                        (255, 120, 175))
        if self.t > 1.2:
            f3 = self.app.fonts[("ui", 13)]
            t3 = "pulsa cualquier tecla para reiniciar con mas amor"
            w3 = f3.size(t3)[0]
            surf.blit(f3.render(t3, True, (150, 130, 140)),
                      (C.VW // 2 - w3 // 2, C.VH - 110))

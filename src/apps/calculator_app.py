"""calculator.exe — la calculadora clasica de Win98, con trucos."""
import math
import random

import pygame

from src import config as C
from src.content import load_tricks
from src.engine.gui import AppBody, bevel, pixel_heart, push_button


class CalculatorBody(AppBody):
    BUTTONS = [
        ["C", "inf", "<", "/"],
        ["7", "8", "9", "*"],
        ["4", "5", "6", "-"],
        ["1", "2", "3", "+"],
        ["0", ".", "=", ""],
    ]

    def __init__(self, app):
        super().__init__(app)
        self.tricks = load_tricks()
        self.tokens = []
        self.current = ""
        self.acc = None
        self.op = None
        self.message = None
        self.error = False
        self._btn_rects = []
        self._hover_btn = None
        self.pressed = None
        self.particles = []
        self.blink = 0.0
        self.menus = [
            ("&Edicion", [("&Copiar", "copy")]),
            ("&Ver", [("&Estandar", "std", {"checked": True})]),
            ("A&yuda", [("&Acerca de Calculator...", "about")]),
        ]
        self.status = ["HALF.YEAR calc", "modo: amor"]

    def wm(self):
        return self.app.scenes.get("desktop").wm

    def on_menu(self, action):
        if action == "copy":
            self.app.toasts.show("Calculator",
                                 "resultado copiado al corazon", icon="heart")
            self.sfx("ding")
        elif action == "about":
            self.wm().message_box(
                self.app, "Acerca de Calculator",
                ["Calculator de HALF.YEAR  ·  version 6.0",
                 "",
                 "parece una calculadora normal.",
                 "prueba la operacion mas grande que existe."],
                icon="calculator", buttons=(("&Aceptar", "ok"),))

    # ------------------------------------------------------------ logica
    def _flush_current(self):
        if self.current:
            v = math.inf if self.current == "inf" else float(self.current)
            self.tokens.append(self.current)
            self.current = ""
            return v
        return None

    def _reset(self):
        self.tokens, self.current, self.acc, self.op = [], "", None, None
        self.message = None
        self.error = False

    def press(self, key, sound=True):
        if sound:
            self.sfx("key")
        if self.message is not None or self.error:
            self._reset()
            if key in ("C", "=", "inf"):
                return
        if key == "C":
            self._reset()
            return
        if key == "inf":
            if not self.current:
                self.current = "inf"
            return
        if key == "<":
            if self.current and self.current != "inf":
                self.current = self.current[:-1]
            elif self.current == "inf":
                self.current = ""
            elif self.tokens:
                t = self.tokens.pop()
                if t not in "+-*/":
                    self.current = "" if t == "inf" else t
            return
        if key in "+-*/":
            v = self._flush_current()
            if v is not None and self.op is None:
                self.acc = v
                self.op = key
                self.tokens.append(key)
            elif self.acc is not None and self.op and not self.current:
                self.op = key
                if self.tokens and self.tokens[-1] in "+-*/":
                    self.tokens[-1] = key
            return
        if key == ".":
            if "inf" not in self.current and "." not in self.current:
                self.current = (self.current or "0") + "."
            return
        if key.isdigit():
            if self.current == "inf":
                self.current = ""
            self.current += key
            return
        if key == "=":
            v = self._flush_current()
            key_expr = "".join(self.tokens)
            if key_expr in self.tricks:
                self.message = self.tricks[key_expr]
                self.tokens, self.current, self.acc, self.op = [], "", None, None
                self._burst()
                self.sfx("achieve")
                self.app.toasts.show("Calculator",
                                     "resultado: " + self.message[:28],
                                     icon="heart")
                return
            if self.acc is not None and self.op and v is not None:
                try:
                    res = {"+": lambda a, b: a + b, "-": lambda a, b: a - b,
                           "*": lambda a, b: a * b,
                           "/": lambda a, b: a / b}[self.op](self.acc, v)
                except ZeroDivisionError:
                    self.error = True
                    self.tokens, self.current, self.acc, self.op = [], "", None, None
                    self.sfx("error")
                    return
                self.current = "inf" if res == math.inf \
                    else f"{res:.6f}".rstrip("0").rstrip(".")
                self.tokens = []
                self.acc, self.op = None, None

    def _burst(self):
        # estalla desde el banner del mensaje, no desde el display
        for _ in range(30):
            self.particles.append(dict(
                x=random.uniform(-90, 90), y=random.uniform(-10, 10),
                vx=random.uniform(-90, 90), vy=random.uniform(-260, -90),
                life=random.uniform(0.7, 1.4), size=random.randint(2, 4),
                col=random.choice([(255, 92, 146), (255, 150, 190),
                                   (255, 200, 220), (244, 88, 148)])))

    def update(self, dt):
        self.blink += dt
        if self.pressed:
            k, t = self.pressed
            t -= dt
            self.pressed = (k, t) if t > 0 else None
        for p in self.particles:
            p["life"] -= dt
            p["vy"] += 420 * dt
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
        self.particles = [p for p in self.particles if p["life"] > 0]

    # ------------------------------------------------------------ layout
    def _layout(self, rect):
        pad = 10
        display = pygame.Rect(rect.x + pad, rect.y + 10, rect.w - pad * 2, 60)
        banner_h = 40 if self.message else 0
        banner = pygame.Rect(rect.x + pad, display.bottom + 8, rect.w - pad * 2,
                             banner_h)
        top = display.bottom + 8 + banner_h + (8 if banner_h else 0)
        gap = 6
        bw = (rect.w - pad * 2 - 3 * gap) / 4
        bh = 40
        self._btn_rects = []
        for r, row in enumerate(self.BUTTONS):
            c = 0
            for key in row:
                if not key:
                    c += 1
                    continue
                w2 = bw * 2 + gap if key == "0" else bw
                self._btn_rects.append((
                    key, pygame.Rect(rect.x + pad + c * (bw + gap),
                                     top + r * (bh + gap), w2, bh)))
                c += 2 if key == "0" else 1
        return display, banner

    def handle_event(self, e, rect):
        self._layout(rect)
        if e.type == pygame.MOUSEMOTION:
            self._hover_btn = None
            for key, r in self._btn_rects:
                if r.collidepoint(e.pos):
                    self._hover_btn = key
            return False
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for key, r in self._btn_rects:
                if r.collidepoint(e.pos):
                    self.press(key)
                    self.pressed = (key, 0.14)
                    return True
        if e.type == pygame.KEYDOWN:
            k = e.key
            uni = getattr(e, "unicode", "") or ""
            if k in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.press("=", sound=False)
                self.pressed = ("=", 0.14)
            elif k == pygame.K_BACKSPACE:
                self.press("<", sound=False)
                self.pressed = ("<", 0.14)
            elif k == pygame.K_ESCAPE:
                self.press("C", sound=False)
                self.pressed = ("C", 0.14)
            elif uni.isdigit():
                self.press(uni, sound=False)
                self.pressed = (uni, 0.14)
            elif uni in "+-*/.":
                self.press(uni, sound=False)
                self.pressed = (uni, 0.14)
            elif uni.lower() == "i":
                self.press("inf", sound=False)
                self.pressed = ("inf", 0.14)
            else:
                return False
            return True
        return False

    # ------------------------------------------------------------ dibujo
    def draw(self, surf, fonts, rect, focused):
        _ = focused
        # cuerpo plastico
        pygame.draw.rect(surf, (198, 186, 196), rect)
        for i in range(0, rect.h, 3):
            pygame.draw.line(surf, (204, 192, 202), (rect.x, rect.y + i),
                             (rect.right, rect.y + i))
        display, banner = self._layout(rect)

        # pantalla LCD hundida
        pygame.draw.rect(surf, (40, 42, 46), display)
        bevel(surf, display, "in", 1, colors=dict(
            HL=(255, 246, 250), LT=(226, 210, 220), FACE=(198, 186, 196),
            SH=(140, 118, 132), DK=(96, 76, 90)))
        lcd = display.inflate(-6, -6)
        pygame.draw.rect(surf, (198, 214, 158), lcd)
        pygame.draw.rect(surf, (168, 186, 132), lcd, 1)
        pygame.draw.line(surf, (214, 228, 178), (lcd.x + 4, lcd.y + 2),
                         (lcd.right - 5, lcd.y + 2))

        f_small = fonts[("ui", 12)]
        f_big = fonts[("ui_b", 24)]
        expr = "".join(self.tokens)
        if self.current:
            expr += self.current.replace("inf", "inf")
        if self.error:
            expr = "Error"
        if self.message is not None:
            expr = ""
        te = f_small.render((expr[-24:] if expr else "0"), True, (88, 104, 62))
        surf.blit(te, (lcd.right - te.get_width() - 8, lcd.y + 4))
        shown = "0"
        if self.error:
            shown = "Error"
        elif self.message is not None:
            shown = ""
        elif self.current:
            shown = self.current
        elif self.tokens:
            shown = ""
        t = f_big.render(shown, True, (52, 66, 36))
        if t.get_width() > lcd.w - 16:
            t = f_big.render(shown[-16:], True, (52, 66, 36))
        surf.blit(t, (lcd.right - t.get_width() - 8,
                      lcd.bottom - t.get_height() - 4))
        if int(self.blink * 2) % 2 == 0 and not self.message and not self.error:
            pygame.draw.rect(surf, (52, 66, 36),
                             (lcd.right - 6, lcd.bottom - 20, 2, 15))

        # banner del truco
        if self.message:
            pygame.draw.rect(surf, (255, 238, 190), banner)
            bevel(surf, banner, "in", 1)
            hp = self.images.get("heart_taskbar")
            if hp is not None:
                surf.blit(hp, (banner.x + 12, banner.centery - 8))
            fb = fonts[("ui_b", 14)]
            msg = self.message
            while fb.size(msg)[0] > banner.w - 44 and len(msg) > 4:
                msg = msg[:-1]
            tm = fb.render(msg, True, (110, 70, 20))
            surf.blit(tm, tm.get_rect(midleft=(banner.x + 32, banner.centery)))

        # botonera clasica
        colors = {
            "C": (232, 176, 168), "inf": (168, 210, 180), "<": (232, 176, 168),
            "=": (255, 84, 140),
            "/": (255, 150, 180), "*": (255, 150, 180),
            "-": (255, 150, 180), "+": (255, 150, 180),
        }
        f_key = fonts[("ui_b", 17)]
        for key, r in self._btn_rects:
            is_pressed = self.pressed and self.pressed[0] == key
            state = "pressed" if is_pressed else "normal"
            push_button(surf, r, "", fonts, state=state)
            glyph = {"inf": "inf", "<": "<-", "*": "x", "/": "/"}.get(key, key)
            col = C.TEXT_DARK
            if key in colors:
                col = (255, 255, 255) if key in ("=", "+", "-", "*", "/") \
                    else C.TEXT_DARK
            t = f_key.render(glyph, True, col)
            surf.blit(t, t.get_rect(center=r.center))

        # marca
        f_brand = fonts[("ui", 11)]
        surf.blit(f_brand.render("HALF.YEAR", True, (110, 90, 104)),
                  (rect.x + 12, rect.bottom - 16))
        hp = self.images.get("heart_taskbar")
        if hp is not None:
            surf.blit(hp, (rect.right - 24, rect.bottom - 16))

        # particulas (corazones pixel) desde el banner
        for p in self.particles:
            pixel_heart(surf, int(banner.centerx + p["x"]),
                        int(banner.centery + p["y"]), p["size"], p["col"])

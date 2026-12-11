"""Calendar.exe — calendario clasico + contador exacto de nosotros."""
import calendar as _cal
import datetime as _dt
import math

import pygame

from src import config as C
from src.engine.gui import AppBody, bevel, pixel_heart

START = _dt.datetime(2026, 6, 12, 12, 14)

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
DIAS = ["L", "M", "X", "J", "V", "S", "D"]
QUOTE = "Algunos dias solo son fechas, pero este lo hicimos nuestro."


def add_months(dt, n):
    y = dt.year + (dt.month - 1 + n) // 12
    m = (dt.month - 1 + n) % 12 + 1
    d = min(dt.day, _cal.monthrange(y, m)[1])
    return dt.replace(year=y, month=m, day=d)


def elapsed_parts(start, now):
    months = 0
    while add_months(start, months + 1) <= now:
        months += 1
    rest = now - add_months(start, months)
    weeks, days = divmod(rest.days, 7)
    hours, rem = divmod(rest.seconds, 3600)
    minutes, seconds = divmod(rem, 60)
    return dict(months=months, weeks=weeks, days=days,
                hours=hours, minutes=minutes, seconds=seconds)


class _Unit:
    def __init__(self, value):
        self.value = value
        self.prev = value
        self.t = 1.0

    def set(self, value):
        if value != self.value:
            self.prev = self.value
            self.value = value
            self.t = 0.0

    def update(self, dt):
        if self.t < 1.0:
            self.t = min(1.0, self.t + dt * 5.0)


class CalendarBody(AppBody):
    def __init__(self, app):
        super().__init__(app)
        self.view = _dt.date.today().replace(day=1)
        self.quote_visible = False
        self.quote_a = 0.0
        p = elapsed_parts(START, _dt.datetime.now())
        self.units = {k: _Unit(v) for k, v in p.items()}
        self.last_sec = -1
        self._nav_hover = None
        self.menus = [
            ("&Ver", [
                ("&Hoy", "today"),
                None,
                ("Mes &anterior", "prev"),
                ("Mes &siguiente", "next"),
                None,
                ("&Ir al dia 12", "goto12"),
            ]),
            ("A&yuda", [("&Acerca de Calendar...", "about")]),
        ]
        self.status = ["diciembre 2026", "12.12.2026: medio ano"]

    def wm(self):
        return self.app.scenes.get("desktop").wm

    def on_menu(self, action):
        if action == "today":
            self.view = _dt.date.today().replace(day=1)
            self.sfx("click")
        elif action == "prev":
            self._shift(-1)
        elif action == "next":
            self._shift(1)
        elif action == "goto12":
            self.view = _dt.date(2026, 12, 1)
            self.quote_visible = True
            self.sfx("ding")
        elif action == "about":
            self.wm().message_box(
                self.app, "Acerca de Calendar",
                ["Calendar de HALF.YEAR  ·  version 6.0",
                 "",
                 "el unico calendario que cuenta lo importante:",
                 "cuanto llevamos siendo nosotros."],
                icon="calendar", buttons=(("&Aceptar", "ok"),))

    def _shift(self, n):
        y, m = self.view.year, self.view.month + n
        if m == 0:
            y, m = y - 1, 12
        if m == 13:
            y, m = y + 1, 1
        self.view = self.view.replace(year=y, month=m)
        self.sfx("tick")

    def update(self, dt):
        now = _dt.datetime.now()
        if now.second != self.last_sec:
            self.last_sec = now.second
            p = elapsed_parts(START, now)
            for k, v in p.items():
                self.units[k].set(v)
        for u in self.units.values():
            u.update(dt)
        target = 1.0 if self.quote_visible else 0.0
        self.quote_a += (target - self.quote_a) * min(1.0, dt * 10)

    # --------------------------------------------------
    def _grid(self, rect):
        pad = 10
        top = rect.y + 46
        cw = (rect.w - pad * 2) / 7
        ch = 30
        cells = []
        year, month = self.view.year, self.view.month
        first_wd = _cal.monthrange(year, month)[0]
        n_days = _cal.monthrange(year, month)[1]
        for i in range(first_wd):
            cells.append((None, None, pygame.Rect(
                rect.x + pad + i * cw, top + 18, cw, ch)))
        for d in range(1, n_days + 1):
            i = first_wd + d - 1
            col, row = i % 7, i // 7
            cells.append((d, _dt.date(year, month, d), pygame.Rect(
                rect.x + pad + col * cw, top + 18 + row * ch, cw, ch)))
        return cells, pygame.Rect(rect.x + pad, top, cw * 7, 18 + 6 * ch)

    def _nav_rects(self, rect):
        return (pygame.Rect(rect.x + 10, rect.y + 10, 26, 26),
                pygame.Rect(rect.right - 36, rect.y + 10, 26, 26))

    def _day12_rect(self, rect):
        cells, _ = self._grid(rect)
        for d, date, cell in cells:
            if d == 12:
                return cell
        return None

    def handle_event(self, e, rect):
        if e.type == pygame.MOUSEMOTION:
            prev, nxt = self._nav_rects(rect)
            self._nav_hover = None
            if prev.collidepoint(e.pos):
                self._nav_hover = "prev"
            elif nxt.collidepoint(e.pos):
                self._nav_hover = "next"
            return False
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            prev, nxt = self._nav_rects(rect)
            if prev.collidepoint(e.pos):
                self._shift(-1)
                return True
            if nxt.collidepoint(e.pos):
                self._shift(1)
                return True
            d12 = self._day12_rect(rect)
            if d12 and d12.collidepoint(e.pos):
                self.quote_visible = not self.quote_visible
                self.sfx("ding" if self.quote_visible else "tick")
                return True
        return False

    # --------------------------------------------------
    def _draw_unit(self, surf, fonts, r, unit, label):
        pygame.draw.rect(surf, (255, 255, 255), r)
        bevel(surf, r, "in", 1)
        f_val = fonts[("ui_b", 20)]
        t = unit.t
        clip = surf.get_clip()
        surf.set_clip(r.inflate(-2, -2))
        if t < 1.0:
            p = f_val.render(str(unit.prev), True, (226, 196, 190))
            surf.blit(p, p.get_rect(midbottom=(r.centerx, r.bottom - 18)))
        v = f_val.render(str(unit.value), True, (196, 62, 74))
        off = 0 if t >= 1.0 else int((1 - t) * r.h)
        surf.blit(v, v.get_rect(midbottom=(r.centerx, r.bottom - 18 + off)))
        surf.set_clip(clip)
        f_lab = fonts[("ui", 12)]
        lab = f_lab.render(label, True, (150, 120, 108))
        surf.blit(lab, lab.get_rect(midbottom=(r.centerx, r.bottom - 3)))

    def draw(self, surf, fonts, rect, focused):
        _ = focused
        pygame.draw.rect(surf, (252, 246, 236), rect)
        # textura de papel sutil
        tex = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        for yy in range(0, rect.h, 17):
            for xx in range(0, rect.w, 19):
                pygame.draw.circle(tex, (180, 150, 120, 8), (xx + 3, yy + 5), 1)
        surf.blit(tex, rect.topleft)

        # cabecera
        f_month = fonts[("serif_b", 22)]
        label = f"{MESES[self.view.month - 1]} {self.view.year}"
        t = f_month.render(label, True, (58, 42, 36))
        surf.blit(t, t.get_rect(midtop=(rect.centerx, rect.y + 8)))
        prev, nxt = self._nav_rects(rect)
        for r, key, d in ((prev, "prev", -1), (nxt, "next", 1)):
            hov = self._nav_hover == key
            pygame.draw.rect(surf, C.CHROME["FACE"], r)
            bevel(surf, r, "out", 1)
            if hov:
                pygame.draw.rect(surf, C.CHROME["LT"], r.inflate(-3, -3))
            # flecha triangular pixel (verticales de altura decreciente)
            cx, cy = r.centerx, r.centery
            col = (196, 62, 74)
            for i in range(7):
                x = cx + d * (i - 3)
                pygame.draw.line(surf, col, (x, cy - 6 + i), (x, cy + 6 - i))

        cells, grid = self._grid(rect)
        # campo hundido
        pygame.draw.rect(surf, (255, 255, 255), grid)
        bevel(surf, grid, "in", 1)
        # cabecera de dias
        head = pygame.Rect(grid.x, grid.y, grid.w, 18)
        pygame.draw.rect(surf, C.CHROME["FACE"], head)
        pygame.draw.line(surf, C.CHROME["SH"], (head.x, head.bottom - 1),
                         (head.right - 1, head.bottom - 1))
        fd = fonts[("ui_b", 12)]
        for i, name in enumerate(DIAS):
            col = (168, 90, 108) if i >= 5 else (110, 92, 84)
            tt = fd.render(name, True, col)
            surf.blit(tt, tt.get_rect(midtop=(grid.x + (i + 0.5) * grid.w / 7,
                                               grid.y + 3)))

        today = _dt.date.today()
        f_num = fonts[("ui", 14)]
        f_num_b = fonts[("ui_b", 14)]
        for d, date, cell in cells:
            if d is None:
                continue
            inner = cell.inflate(-4, -3)
            weekend = date.weekday() >= 5
            if weekend:
                pygame.draw.rect(surf, (252, 238, 240), inner)
            if d == 12:
                pygame.draw.rect(surf, (206, 62, 72), inner)
                pygame.draw.rect(surf, (150, 36, 48), inner, 1)
                t2 = f_num_b.render(str(d), True, (255, 255, 255))
                surf.blit(t2, t2.get_rect(center=(cell.centerx, cell.centery - 3)))
                pixel_heart(surf, int(cell.centerx) - 4, int(cell.centery) + 4, 1,
                            (255, 220, 226))
                # pulso dorado cuando se ve diciembre 2026 (el gran dia)
                if self.view.year == 2026 and self.view.month == 12:
                    pulse = (math.sin(pygame.time.get_ticks() * 0.005) + 1) / 2
                    ring = inner.inflate(3 + int(pulse * 3),
                                         2 + int(pulse * 2))
                    pygame.draw.rect(surf, (240, 186, 70), ring,
                                     1 + int(pulse * 2))
            elif date == today:
                pygame.draw.rect(surf, (255, 238, 220), inner)
                pygame.draw.rect(surf, (206, 120, 90), inner, 1)
                t2 = f_num_b.render(str(d), True, (150, 80, 60))
                surf.blit(t2, t2.get_rect(center=cell.center))
            else:
                col = (150, 120, 106) if weekend else (110, 92, 84)
                t2 = f_num.render(str(d), True, col)
                surf.blit(t2, t2.get_rect(center=cell.center))

        # contador
        cy = grid.bottom + 8
        panel = pygame.Rect(rect.x + 10, cy, rect.w - 20, 78)
        pygame.draw.rect(surf, (255, 255, 255), panel)
        bevel(surf, panel, "in", 1)
        f_cap = fonts[("ui", 12)]
        cap = "juntos desde el 12.06.2026 a las 12:14  -  tiempo exacto"
        surf.blit(f_cap.render(cap, True, (160, 120, 108)), (panel.x + 10, panel.y + 6))

        items = [("months", "meses"), ("weeks", "sem"), ("days", "dias"),
                 ("hours", "horas"), ("minutes", "min"), ("seconds", "seg")]
        cw = (panel.w - 10) / 6
        for i, (key, lab) in enumerate(items):
            r = pygame.Rect(panel.x + 5 + i * cw, panel.y + 22, cw - 4, 52)
            self._draw_unit(surf, fonts, r, self.units[key], lab)

        if self.quote_a < 0.01:
            fh = fonts[("ui", 12)]
            hint = fh.render("toca el dia 12", True, (196, 168, 152))
            surf.blit(hint, hint.get_rect(midtop=(rect.centerx, panel.bottom + 8)))

        # frase
        if self.quote_a > 0.01:
            qh = int(34 * self.quote_a)
            q = pygame.Rect(rect.x + 10, panel.bottom + 6, rect.w - 20, qh)
            if q.h > 6:
                alpha = int(255 * self.quote_a)
                box = pygame.Surface((q.w, q.h), pygame.SRCALPHA)
                pygame.draw.rect(box, (255, 238, 196, alpha), box.get_rect())
                pygame.draw.rect(box, (206, 170, 96, alpha), box.get_rect(), 1)
                surf.blit(box, q.topleft)
                f_q = fonts[("serif", 14)]
                tq = f_q.render(f'"{QUOTE}"', True, (120, 84, 30))
                tq.set_alpha(alpha)
                surf.blit(tq, tq.get_rect(center=q.center))

        self.status = [f"{MESES[self.view.month - 1]} {self.view.year}",
                       "12.12.2026: nuestro medio ano"]

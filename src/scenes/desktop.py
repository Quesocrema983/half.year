"""Escritorio HALF.YEAR: iconos, taskbar Win98 rosa, menu Inicio, contextual.

Todo con cromo clasico: botones biselados, bandeja hundida con reloj,
menu Inicio con franja lateral, submenu de Programas, dialogo Ejecutar,
secuencia de apagado, easter eggs (teclear 'mia' o 'te amo'), el momento
12:14 del 12.12.2026 y lluvia de corazones.
"""
import datetime
import math
import random

import pygame

from src import config as C
from src.apps.registry import APPS, APP_BY_ID, make_body
from src.engine.gui import (UIWindow, bevel, draw_menu_panel, measure_menu,
                            parse_accel, pixel_heart, push_button,
                            radio_box, render_accel, vgrad, MenuState,
                            _menu_item_height)


# ================================================================ iconos
class DesktopIcon:
    CELL_W = 96
    CELL_H = 84

    def __init__(self, app, image, x, y):
        self.app = app
        self.image = image
        self.rect = pygame.Rect(x, y, self.CELL_W, self.CELL_H)
        self.selected = False

    def icon_rect(self):
        return pygame.Rect(self.rect.x + (self.rect.w - 36) // 2,
                           self.rect.y + 6, 36, 36)

    def draw(self, surf, fonts):
        icon = self.image
        if icon.get_width() != 32:
            icon = pygame.transform.scale(icon, (32, 32))
        ir = self.icon_rect()
        if self.selected:
            sel = ir.inflate(8, 8)
            overlay = pygame.Surface(sel.size, pygame.SRCALPHA)
            pygame.draw.rect(overlay, (*C.SEL_BG, 110), overlay.get_rect())
            surf.blit(overlay, sel.topleft, special_flags=pygame.BLEND_RGBA_MULT)
        surf.blit(icon, ir.topleft)
        if self.selected:
            pygame.draw.rect(surf, (255, 255, 255), ir.inflate(8, 8), 1)
        f = fonts[("ui", 13)]
        y = ir.bottom + 4
        for line in self.app_def_label_lines():
            t = f.render(line, True, (255, 255, 255))
            lx = self.rect.x + (self.rect.w - t.get_width()) // 2
            if self.selected:
                pad = pygame.Rect(lx - 3, y - 1, t.get_width() + 6,
                                  t.get_height() + 1)
                pygame.draw.rect(surf, C.SEL_BG, pad)
            sh = f.render(line, True, (60, 16, 40))
            surf.blit(sh, (lx + 1, y + 1))
            if self.selected:
                surf.blit(f.render(line, True, (255, 255, 255)), (lx, y))
            else:
                surf.blit(t, (lx, y))
            y += 15

    def app_def_label_lines(self):
        return self.app["label_lines"]


# ================================================================ taskbar
class Taskbar:
    START_W = 92
    TRAY_PAD = 8

    def __init__(self, app):
        self.app = app
        self.start_rect = pygame.Rect(3, 0, self.START_W, 0)
        self.quick = []
        self.tray_rect = pygame.Rect(0, 0, 0, 0)
        self.vol_rect = pygame.Rect(0, 0, 0, 0)
        self.heart_rect = pygame.Rect(0, 0, 0, 0)
        self.clock_rect = pygame.Rect(0, 0, 0, 0)
        self.tt = app.tooltips

    # -------------------------------------------------- geometria
    def rect(self):
        return pygame.Rect(0, C.VH - C.TASKBAR_H, C.VW, C.TASKBAR_H)

    def _layout(self):
        r = self.rect()
        self.start_rect = pygame.Rect(3, r.y + 3, self.START_W, C.TASKBAR_H - 6)
        self.quick = []
        x = self.start_rect.right + 10
        for app_id in ("spotify", "minecraft", "calculator"):
            self.quick.append((app_id,
                               pygame.Rect(x, r.y + 9, 22, 22)))
            x += 26
        qx_end = x + 2
        tray_w = 132
        self.tray_rect = pygame.Rect(C.VW - tray_w - 4, r.y + 4, tray_w,
                                     C.TASKBAR_H - 8)
        self.vol_rect = pygame.Rect(self.tray_rect.x + 6, r.y + 11, 16, 16)
        self.heart_rect = pygame.Rect(self.tray_rect.x + 28, r.y + 11, 16, 16)
        self.led_rect = pygame.Rect(self.tray_rect.x + 52, r.y + 16, 7, 7)
        return qx_end

    # -------------------------------------------------- eventos
    def handle_click(self, pos, scene):
        r = self.rect()
        if not r.collidepoint(pos):
            return False
        if self.start_rect.collidepoint(pos):
            scene.toggle_start_menu()
            return True
        for app_id, q in self.quick:
            if q.collidepoint(pos):
                scene.open_app(app_id)
                return True
        # botones de tarea
        r = self.rect()
        x = self._task_x0()
        for w in scene.wm.all_taskbar_windows():
            btn = pygame.Rect(x, r.y + 4, 158, C.TASKBAR_H - 8)
            if btn.collidepoint(pos):
                if w.minimized:
                    w.minimized = False
                    scene.wm.focus(w)
                    scene.app.sound.play("open", 0.6)
                elif scene.wm.focused is w:
                    scene.wm.minimize(w)
                else:
                    scene.wm.focus(w)
                return True
            x = btn.right + 4
            if x > self.tray_rect.x - 160:
                break
        if self.vol_rect.collidepoint(pos):
            muted = self.app.sound.toggle_mute()
            self.app.sound.play("click")
            self.app.toasts.show(
                "HALF.YEAR",
                "sonido silenciado (pero el amor sigue sonando)" if muted
                else "sonido activado",
                icon="heart")
            return True
        if self.heart_rect.collidepoint(pos):
            scene.heart_rain(28)
            self.app.sound.play("heart")
            return True
        if self.clock_rect.collidepoint(pos):
            scene.open_app("calendar")
            return True
        return True   # click en taskbar vacia: consumido

    def _task_x0(self):
        return self.quick[-1][1].right + 14 if self.quick else \
            self.start_rect.right + 12

    # -------------------------------------------------- dibujo
    def draw(self, surf, fonts, scene):
        r = self.rect()
        ch = C.CHROME
        pygame.draw.rect(surf, ch["FACE"], r)
        pygame.draw.line(surf, ch["HL"], (0, r.y), (C.VW, r.y))
        pygame.draw.line(surf, ch["LT"], (0, r.y + 1), (C.VW, r.y + 1))
        self._layout()

        # --- boton inicio
        pressed = scene.start_menu.open
        s = self.start_rect
        pygame.draw.rect(surf, ch["LT"] if pressed else ch["FACE"], s)
        bevel(surf, s, "in" if pressed else "out", 2)
        flag = self.app.images.get("flag")
        if flag is not None:
            surf.blit(flag, (s.x + 7, s.y + (s.h - flag.get_height()) // 2))
        f = fonts[("ui_b", 16)]
        col = (255, 255, 255)
        t = f.render("Inicio", True, col)
        sh = f.render("Inicio", True, (110, 24, 60))
        surf.blit(sh, (s.x + 33, s.centery - t.get_height() // 2 + 1))
        surf.blit(t, (s.x + 32, s.centery - t.get_height() // 2))

        # separador 1
        sep1 = pygame.Rect(self.start_rect.right + 3, r.y + 6, 2,
                           C.TASKBAR_H - 12)
        bevel(surf, sep1, "groove")

        # --- quick launch
        mouse = pygame.mouse.get_pos()
        mouse = scene.app.to_virtual(mouse)
        for app_id, q in self.quick:
            ic = self.app.images.get(APP_BY_ID[app_id]["icon"])
            if ic is not None:
                small = pygame.transform.scale(ic, (20, 20))
                if q.collidepoint(mouse):
                    pygame.draw.rect(surf, ch["LT"], q)
                    bevel(surf, q, "thin_out")
                surf.blit(small, q.topleft)
            if q.collidepoint(mouse):
                self.tt.request(APP_BY_ID[app_id]["title"], q)

        sep2 = pygame.Rect(self._task_x0() - 9, r.y + 6, 2, C.TASKBAR_H - 12)
        bevel(surf, sep2, "groove")

        # --- botones de ventana
        fb = fonts[("ui", 14)]
        x = self._task_x0()
        for w in scene.wm.all_taskbar_windows():
            btn = pygame.Rect(x, r.y + 4, 158, C.TASKBAR_H - 8)
            if btn.right > self.tray_rect.x - 6:
                break
            active = (scene.wm.focused is w and not w.minimized)
            if active:
                pygame.draw.rect(surf, ch["LT"], btn)
                bevel(surf, btn, "in", 1)
                pygame.draw.line(surf, ch["SH"],
                                 (btn.x + 3, btn.bottom - 1),
                                 (btn.right - 4, btn.bottom - 1))
            else:
                pygame.draw.rect(surf, ch["FACE"], btn)
                bevel(surf, btn, "out", 1)
            ic = w.icon
            tx = btn.x + 6
            if ic is not None:
                surf.blit(pygame.transform.scale(ic, (16, 16)),
                          (tx, btn.centery - 8))
                tx += 20
            label = w.title
            if w.minimized:
                label = "[" + label + "]"
            from src.engine.gui import trunc
            t = fb.render(trunc(fb, label, btn.w - (tx - btn.x) - 8),
                          True, C.TEXT_DARK)
            surf.blit(t, (tx, btn.centery - t.get_height() // 2))
            if btn.collidepoint(mouse):
                self.tt.request(w.title, btn)
            x = btn.right + 4

        # --- bandeja hundida
        tr = self.tray_rect
        pygame.draw.rect(surf, ch["FACE"], tr)
        bevel(surf, tr, "in", 1)
        vol_key = "volume_off" if self.app.sound.muted else "volume"
        vol = self.app.images.get(vol_key)
        if vol is not None:
            surf.blit(vol, self.vol_rect.topleft)
        ht = self.app.images.get("heart_taskbar")
        if ht is not None:
            surf.blit(ht, self.heart_rect.topleft)
        # LED de actividad del disco (parpadeo retro, como una PC de verdad)
        led_t = pygame.time.get_ticks() * 0.001
        led_on = (int(led_t * 2.3) % 3) != 0
        pygame.draw.rect(surf, (84, 54, 66),
                         (self.led_rect.x - 1, self.led_rect.y - 1, 9, 9))
        pygame.draw.rect(surf, (118, 214, 116) if led_on else (60, 38, 48),
                         self.led_rect)
        if led_on:
            pygame.draw.rect(surf, (188, 245, 186),
                             (self.led_rect.x + 1, self.led_rect.y + 1, 2, 2))
        # reloj dentro de la bandeja hundida
        now = datetime.datetime.now()
        fcl = fonts[("ui", 15)]
        txt = now.strftime("%H:%M")
        ct = fcl.render(txt, True, C.TEXT_DARK)
        self.clock_rect = pygame.Rect(tr.right - ct.get_width() - 12, tr.y + 4,
                                      ct.get_width() + 8, tr.h - 8)
        surf.blit(ct, (self.clock_rect.x + 4, tr.centery - ct.get_height() // 2))
        if self.vol_rect.inflate(4, 4).collidepoint(mouse):
            self.tt.request("volumen: silencio" if self.app.sound.muted
                            else "volumen activo", self.vol_rect)
        if self.heart_rect.inflate(4, 4).collidepoint(mouse):
            self.tt.request("6 meses ♥", self.heart_rect)
        if self.led_rect.inflate(4, 4).collidepoint(mouse):
            self.tt.request("disco: LOVE.SYS (6 GB de amor)", self.led_rect)
        if self.clock_rect.collidepoint(mouse):
            self.tt.request(now.strftime("%d/%m/%Y · juntos desde 12/06/2026"),
                            self.clock_rect)


# ================================================================ inicio
class StartMenu:
    """Menu Inicio clasico con franja lateral y submenu Programas."""

    W = 232
    ITEM_H = 32

    def __init__(self, app):
        self.app = app
        self.open = False
        self.hover = -1
        self.sub_hover = -1
        self.rect = pygame.Rect(0, 0, self.W, 0)
        self.sub_rect = pygame.Rect(0, 0, 0, 0)
        self._items = self._build_items()

    def _build_items(self):
        return [
            ("&Programas", "programs", "folder"),
            None,
            ("&Favoritos", "favorites", "heart"),
            ("&Buscar recuerdos...", "find", "find"),
            None,
            ("A&yuda", "help", "help"),
            ("&Ejecutar...", "run", "run"),
            None,
            ("Apaga&r...", "shutdown", "shutdown"),
        ]

    def open_at(self):
        h = self._height()
        return pygame.Rect(2, C.VH - C.TASKBAR_H - h, self.W, h)

    def _height(self):
        h = 6
        for it in self._items:
            h += 7 if it is None else self.ITEM_H
        return h + 2

    def item_rect(self, i):
        y = self.rect.y + 4
        for j, it in enumerate(self._items):
            hh = 7 if it is None else self.ITEM_H
            if j == i:
                # los items empiezan DESPUES de la franja lateral (32px)
                return pygame.Rect(self.rect.x + 32, y, self.W - 36, hh)
            y += hh
        return pygame.Rect(0, 0, 0, 0)

    def programs_rect(self):
        return self.item_rect(0)

    def _sub_height(self):
        return 6 + self.ITEM_H * len(APPS) + 2

    def sub_items_rect(self, i):
        y = self.sub_rect.y + 3
        return pygame.Rect(self.sub_rect.x + 3, y + i * self.ITEM_H,
                           self.sub_rect.w - 6, self.ITEM_H)

    def toggle(self):
        self.open = not self.open
        if self.open:
            self.rect = self.open_at()
            self.sub_rect = pygame.Rect(
                self.rect.right - 2,
                self.programs_rect().y - 2,
                218, self._sub_height())
            self.hover = -1
            self.sub_hover = -1
            self.app.sound.play("menu")

    def close(self):
        self.open = False
        self.hover = -1
        self.sub_hover = -1

    # -------------------------------------------------- eventos
    def handle_event(self, e, scene):
        if not self.open:
            return False
        main = self.rect
        sub = self.sub_rect
        if e.type == pygame.MOUSEMOTION:
            self.hover = -1
            self.sub_hover = -1
            if main.collidepoint(e.pos):
                for i, it in enumerate(self._items):
                    if it is not None and self.item_rect(i).collidepoint(e.pos):
                        self.hover = i
                return True
            if sub.collidepoint(e.pos):
                for i in range(len(APPS)):
                    if self.sub_items_rect(i).collidepoint(e.pos):
                        self.sub_hover = i
                return True
            return False
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if main.collidepoint(e.pos):
                for i, it in enumerate(self._items):
                    if it is None or not self.item_rect(i).collidepoint(e.pos):
                        continue
                    label, action = it[0], it[1]
                    if action == "programs":
                        # abrir submenu: mantener abierto
                        return True
                    self.activate(action, scene)
                    return True
                return True
            if sub.collidepoint(e.pos):
                for i, a in enumerate(APPS):
                    if self.sub_items_rect(i).collidepoint(e.pos):
                        self.close()
                        scene.app.sound.play("click")
                        scene.open_app(a["id"])
                        return True
                return True
            self.close()
            scene.app.sound.play("click", 0.4)
            return True
        return False

    def activate(self, action, scene):
        self.close()
        scene.app.sound.play("click")
        wm = scene.wm
        app = scene.app
        if action == "favorites":
            scene.open_app("things")
        elif action == "find":
            scene.open_app("messages")
        elif action == "help":
            wm.message_box(
                app, "Acerca de HALF.YEAR",
                ["HALF.YEAR  ·  version 6.0 (build 12.12.2026)",
                 "",
                 "un sistema operativo hecho a mano",
                 "para una sola usuaria: Mia.",
                 "",
                 "memoria: 524288K de amor",
                 "procesador: Sweetheart x2 @ 6 meses",
                 "licencia: todos los corazones reservados"],
                icon="heart",
                buttons=(("&Aceptar", "ok"),))
        elif action == "run":
            scene.open_run_dialog()
        elif action == "shutdown":
            scene.open_shutdown_dialog()

    # -------------------------------------------------- dibujo
    def draw(self, surf, fonts, scene):
        if not self.open:
            return
        ch = C.CHROME
        r = self.rect
        pygame.draw.rect(surf, ch["FACE"], r)
        bevel(surf, r, "out", 1)
        pygame.draw.rect(surf, ch["DK"], r.inflate(-2, -2), 1)
        # franja lateral
        side = pygame.Rect(r.x + 3, r.y + 3, 26, r.h - 6)
        vgrad(surf, side, C.START_SIDE_TOP, C.START_SIDE_BOT)
        # texto vertical (rotado 90 grados, pegado abajo)
        f = fonts[("ui_b", 17)]
        txt = "HALF.YEAR"
        tsurf = f.render(txt, True, (255, 255, 255))
        sh = f.render(txt, True, (110, 20, 60))
        rot = pygame.transform.rotate(tsurf, 90)
        rot_sh = pygame.transform.rotate(sh, 90)
        vert_final = pygame.Surface(rot.get_size(), pygame.SRCALPHA)
        vert_final.blit(rot_sh, (1, 1))
        vert_final.blit(rot, (0, 0))
        surf.blit(vert_final, (side.x + (side.w - vert_final.get_width()) // 2,
                               side.bottom - vert_final.get_height() - 8))
        pixel_heart(surf, side.centerx - 8, side.y + 8, 2, (255, 170, 205))
        # items
        fm = fonts[("ui", 15)]
        for i, it in enumerate(self._items):
            ir = self.item_rect(i)
            if it is None:
                groove = pygame.Rect(r.x + 36, ir.y + 2, r.w - 44, 2)
                bevel(surf, groove, "groove")
                continue
            label, _action, icon_key = it
            hov = (self.hover == i)
            if hov:
                pygame.draw.rect(surf, C.SEL_BG, ir)
            clean, _ = parse_accel(label)
            ic = self.app.images.get(icon_key)
            if ic is not None:
                surf.blit(ic, (ir.x + 6, ir.y + (ir.h - ic.get_height()) // 2))
            t = render_accel(fm, label, C.SEL_TEXT if hov else C.TEXT_DARK)
            surf.blit(t, (ir.x + 36, ir.centery - t.get_height() // 2))
            if icon_key == "folder":
                tri_r = pygame.Rect(ir.right - 18, ir.centery - 4, 8, 9)
                col = C.SEL_TEXT if hov else ch["DK"]
                for k in range(5):
                    pygame.draw.line(surf, col,
                                     (tri_r.x + k, tri_r.y + k),
                                     (tri_r.x + k, tri_r.bottom - 4 - k))
        # submenu programas
        sr = self.sub_rect
        if self.hover == 0:
            pygame.draw.rect(surf, ch["FACE"], sr)
            bevel(surf, sr, "out", 1)
            pygame.draw.rect(surf, ch["DK"], sr.inflate(-2, -2), 1)
            fb = fonts[("ui", 15)]
            for i, a in enumerate(APPS):
                ir = self.sub_items_rect(i)
                hov = (self.sub_hover == i)
                if hov:
                    pygame.draw.rect(surf, C.SEL_BG, ir)
                ic = self.app.images.get(a["icon"])
                if ic is not None:
                    surf.blit(ic, (ir.x + 6, ir.y + (ir.h - ic.get_height()) // 2))
                t = fb.render(" ".join(a["label_lines"]), True,
                              C.SEL_TEXT if hov else C.TEXT_DARK)
                surf.blit(t, (ir.x + 36, ir.centery - t.get_height() // 2))


# ================================================================ momento
class MomentOverlay:
    """El minuto exacto: 12.12.2026 a las 12:14 — 6 meses exactos.

    Velo oscuro sobre todo el escritorio + tarjeta estilo Win98 con el
    mensaje. Modal: solo se cierra con su boton (o Enter/Escape).
    """

    W, H = 560, 400

    def __init__(self, app):
        self.app = app
        self.rect = pygame.Rect((C.VW - self.W) // 2,
                                (C.VH - C.TASKBAR_H - self.H) // 2 - 10,
                                self.W, self.H)
        self.t = 0.0
        self.done = False
        self._pop = 0.0          # animacion de entrada (0 -> 1)

    def update(self, dt):
        self.t += dt
        if self._pop < 1.0:
            self._pop = min(1.0, self._pop + dt * 3.2)

    def _btn_rect(self):
        return pygame.Rect(self.rect.centerx - 78, self.rect.bottom - 46,
                           156, 32)

    def handle_event(self, e):
        if e.type == pygame.KEYDOWN and e.key in (
                pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE):
            self.done = True
            self.app.sound.play("close")
            return True
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self._btn_rect().collidepoint(e.pos):
                self.done = True
                self.app.sound.play("heart", 0.8)
                return True
            return True      # clicks fuera: modal, se consumen
        return False

    def draw(self, surf, fonts):
        # velo oscuro que se funde
        veil = pygame.Surface((C.VW, C.VH), pygame.SRCALPHA)
        veil.fill((28, 6, 18, int(150 * self._pop)))
        surf.blit(veil, (0, 0))

        # tarjeta con animacion de "pop" (escala 0.94 -> 1.0)
        scale = 0.94 + 0.06 * self._pop
        w, h = int(self.W * scale), int(self.H * scale)
        r = pygame.Rect(0, 0, w, h)
        r.center = self.rect.center
        ch = C.CHROME
        pygame.draw.rect(surf, ch["DK"], r)                  # marco oscuro
        pygame.draw.rect(surf, ch["FACE"], r.inflate(-2, -2))
        bevel(surf, r.inflate(-4, -4), "out", 2)

        # barra de titulo gradiente
        tb = pygame.Rect(r.x + 4, r.y + 4, r.w - 8, 30)
        vgrad(surf, tb, C.TITLE_A_TOP, C.TITLE_A_BOT)
        pygame.draw.rect(surf, ch["DK"], tb, 1)
        ft = fonts[("ui_b", 16)]
        tt = ft.render("12:14  ·  el minuto exacto", True, C.TITLE_TEXT_A)
        surf.blit(tt, (tb.x + 10, tb.centery - tt.get_height() // 2))

        # banner con corazon grande
        cy = r.y + 58
        heart = self.app.images.get("heart_big")
        if heart is not None:
            hh = 74
            hs = pygame.transform.scale(heart, (hh, hh))
            # latido: escala 1 + 3% con el pulso del reloj
            pulse = 1.0 + (0.04 if int(self.t * 1.4) % 2 == 0 else 0.0)
            ph = int(hh * pulse)
            hs = pygame.transform.scale(heart, (ph, ph))
            surf.blit(hs, (r.centerx - ph // 2, cy))
            cy += ph + 8

        # titulo grande
        f_big = fonts[("serif_b", 46)]
        t1 = f_big.render("6 meses exactos", True, (150, 20, 74))
        surf.blit(t1, (r.centerx - t1.get_width() // 2, cy))
        cy += t1.get_height() + 10

        # cuerpo
        f_b = fonts[("ui", 16)]
        lines = [
            "el 12 de junio de 2026, a las 12:14, empezó todo.",
            "en este preciso minuto se cumplen 6 meses.",
            "",
            "feliz medio año, Mia.",
        ]
        for ln in lines:
            t = f_b.render(ln, True, C.TEXT_DARK)
            surf.blit(t, (r.centerx - t.get_width() // 2, cy))
            cy += 24

        f_s = fonts[("ui", 14)]
        t2 = f_s.render("con todo mi corazon  ·  tu persona favorita",
                        True, C.TEXT_MID)
        surf.blit(t2, (r.centerx - t2.get_width() // 2, r.bottom - 82))

        # boton
        push_button(surf, self._btn_rect(), "&Te amo", fonts, default=True)


# ================================================================ scene
class DesktopScene:
    def __init__(self, app):
        self.app = app
        from src.engine.gui import WindowManager
        self.wm = WindowManager(sound=app.sound)
        self.taskbar = Taskbar(app)
        self.start_menu = StartMenu(app)
        self.icons = []
        self._build_icons()
        self.last_click = (0.0, None)
        # menu contextual
        self.ctx_rect = None
        self.ctx_items = [
            ("Organi&zar iconos", "arrange"),
            ("&Actualizar", "refresh"),
            None,
            ("Efecto &CRT", "crt", {"check": True}),
            None,
            ("&Propiedades", "props"),
        ]
        self.ctx_hover = -1
        # easter eggs
        self._typed = ""
        self.rain = []
        self.opened_once = set()
        # el momento 12:14 del 12.12.2026
        self._moment = None
        self._moment_fired = False
        self._desktop_t = 0.0
        # lluvia de celebracion (corazones continuos por un rato)
        self._celeb_t = 0.0
        self._celeb_acc = 0.0

    def _build_icons(self):
        self.icons = []
        for i, app_def in enumerate(APPS):
            img = self.app.images.get(app_def["icon"])
            if img is None:
                continue
            self.icons.append(DesktopIcon(app_def, img, 10, 8 + i * DesktopIcon.CELL_H))

    def on_enter(self):
        self._desktop_t = 0.0

    def moment_active(self):
        """True mientras el overlay del minuto 12:14 este en pantalla."""
        return self._moment is not None

    # -------------------------------------------------- apps
    def icon_rect_for(self, app_id):
        for ic in self.icons:
            if ic.app["id"] == app_id:
                return ic.icon_rect()
        return None

    def open_app(self, app_id, payload=None):
        a = APP_BY_ID[app_id]
        n = len([w for w in self.wm.windows if not w.dialog])
        w, h = a["size"]
        x = max(10, (C.VW - w) // 2 + n * 26 - 70)
        y = max(6, (C.VH - C.TASKBAR_H - h) // 2 + n * 24 - 60)
        win = UIWindow(
            app_id, a["title"], pygame.Rect(x, y, w, h),
            make_body(app_id, self.app),
            theme=C.theme_for(app_id),
            icon=self.app.images.get(a["icon"]),
            min_size=(max(300, w - 160), max(240, h - 120)),
        )
        win = self.wm.open(win, from_rect=self.icon_rect_for(app_id))
        if payload and hasattr(win.body, "goto_message"):
            win.body.goto_message(payload["message_id"])
        if app_id == "important" and app_id not in self.opened_once:
            self.opened_once.add(app_id)
        return win

    # -------------------------------------------------- easter eggs
    def heart_rain(self, n=36):
        for _ in range(n):
            self.rain.append(dict(
                x=random.uniform(0, C.VW), y=random.uniform(-500, -10),
                vy=random.uniform(120, 300), sway=random.uniform(0, 6.28),
                cell=random.choice((2, 3, 3, 4)),
                col=random.choice([(255, 120, 175), (255, 170, 205),
                                   (244, 88, 148), (255, 205, 228)]),
                t=0.0))

    # -------------------------------------------------- el momento 12:14
    def _check_moment(self, now=None):
        """Dispara el momento 12.14 una sola vez cuando el reloj llega."""
        if self._moment_fired or self._moment is not None:
            return
        if now is None:
            now = datetime.datetime.now()
        target = datetime.datetime(C.MOMENT_YEAR, C.MOMENT_MONTH,
                                   C.MOMENT_DAY, C.MOMENT_HH, C.MOMENT_MM)
        if now >= target and self._desktop_t >= C.MOMENT_DELAY:
            self._fire_moment()

    def _fire_moment(self):
        """6 meses exactos: fanfarria + tarjeta + lluvia continua."""
        self._moment_fired = True
        self._moment = MomentOverlay(self.app)
        self.heart_rain(90)
        self._celeb_t = 26.0
        self._celeb_acc = 0.0
        self.start_menu.close()
        self.app.sound.play("achieve")
        self.app.sound.play("heart", 0.65)

    # -------------------------------------------------- dialogos
    def open_run_dialog(self):
        def on_action(result, body):
            if result != "ok":
                return
            txt = (body.editable or "").strip()
            if not txt:
                self.wm.message_box(
                    self.app, "Ejecutar",
                    ["escribe algo, mi amor. prueba con 'amor'."],
                    icon="error", buttons=(("&Aceptar", "ok"),))
            elif txt.lower() in ("amor", "te amo"):
                self.heart_rain(46)
                self.app.sound.play("heart")
                self.app.toasts.show("amor.exe",
                                     "ejecutando... no se puede cerrar nunca",
                                     icon="heart")
            elif txt.lower() == "mia":
                self.open_app("love_letter")
                self.app.toasts.show("Mia.exe",
                                     "abriendo la carta para ti",
                                     icon="heart")
            elif txt.lower() in ("spotify", "music"):
                self.open_app("spotify")
            else:
                self.wm.message_box(
                    self.app, "Ejecutar",
                    [f"no se encuentra '{txt}'.",
                     "compruebe que lo escribio con amor."],
                    icon="error", buttons=(("&Aceptar", "ok"),))

        self.wm.message_box(
            self.app, "Ejecutar",
            ["escribe el nombre de un programa y HALF.YEAR lo abrira",
             "(si existe... y si el corazon quiere)."],
            icon="run", buttons=(("&Aceptar", "ok"), ("&Cancelar", "cancel")),
            editable="", on_action=on_action)

    def open_shutdown_dialog(self):
        dlg = ShutdownDialog(self.app, self)
        self.wm.open(dlg)

    def open_properties(self):
        self.wm.message_box(
            self.app, "Propiedades de Pantalla",
            ["pantalla: Corazones de junio (edicion 6 meses)",
             "resolucion: 1280 x 720 pixeles de amor",
             "calidad de color: Rosa verdadero (32 bits)",
             "efecto CRT: " + ("activo" if self.app.crt_on else "desactivado")],
            icon="info", buttons=(("&Aceptar", "ok"), ("&Cancelar", "cancel")))

    def toggle_start_menu(self):
        if self.wm.modal is not None:
            return
        self.start_menu.toggle()

    # -------------------------------------------------- eventos
    def handle_event(self, e):
        # el momento 12:14 es modal sobre absolutamente todo
        if self._moment is not None:
            if self._moment.handle_event(e):
                return

        # dialogo modal abierto: solo wm
        if self.wm.modal is not None:
            self.wm.handle_event(e)
            return

        # menu contextual
        if self.ctx_rect is not None:
            self._handle_ctx(e)
            return

        # start menu
        if self.start_menu.open and self.start_menu.handle_event(e, self):
            return

        if e.type == pygame.MOUSEBUTTONDOWN:
            # taskbar
            if self.taskbar.rect().collidepoint(e.pos):
                if e.button == 1:
                    self.taskbar.handle_click(e.pos, self)
                    return
                return
            # ventanas
            if self.wm.handle_event(e, mouse_pos=e.pos):
                return
            # iconos
            if e.button == 1:
                for icon in self.icons:
                    if icon.rect.collidepoint(e.pos):
                        now = pygame.time.get_ticks() / 1000.0
                        if self.last_click[1] is icon and \
                                now - self.last_click[0] < 0.45:
                            self.open_app(icon.app["id"])
                            self.last_click = (0.0, None)
                        else:
                            self.last_click = (now, icon)
                        for other in self.icons:
                            other.selected = other is icon
                        self.app.sound.play("click", 0.4)
                        return
                for other in self.icons:
                    other.selected = False
                return
            if e.button == 3:   # click derecho escritorio
                self._open_ctx(e.pos)
                return
        elif e.type == pygame.MOUSEMOTION:
            if self.wm.handle_event(e, mouse_pos=e.pos):
                return
        elif e.type == pygame.MOUSEBUTTONUP:
            self.wm.handle_event(e, mouse_pos=e.pos)
        elif e.type in (pygame.KEYDOWN, pygame.MOUSEWHEEL):
            if self.wm.handle_event(e, mouse_pos=getattr(e, "pos", (0, 0))):
                return
            # detectores de tecleo secreto: 'mia' y 'te amo'
            if e.type == pygame.KEYDOWN:
                ch_ = getattr(e, "unicode", "") or ""
                if ch_ and len(ch_) == 1 and (ch_.isalpha() or ch_ == " "):
                    self._typed = (self._typed + ch_.lower())[-14:]
                    if self._typed.endswith("mia"):
                        self._typed = ""
                        self.heart_rain(52)
                        self.app.sound.play("heart")
                        self.app.toasts.show("te amo, Mia",
                                             "detected: 3 letras que lo cambian todo",
                                             icon="heart")
                    elif self._typed.endswith(("te amo", "teamo")):
                        self._typed = ""
                        self.heart_rain(95)
                        self._celeb_t = max(self._celeb_t, 9.0)
                        self._celeb_acc = 0.0
                        self.app.sound.play("heart")
                        self.app.sound.play("achieve", 0.5)
                        self.app.toasts.show(
                            "te amo",
                            "recibido. respuesta automatica: yo mas, siempre",
                            icon="heart")

    # -------------------------------------------------- contextual
    def _open_ctx(self, pos):
        w, h = measure_menu(self.app.fonts, self.ctx_items)
        x = min(pos[0], C.VW - w - 4)
        y = min(pos[1], C.VH - C.TASKBAR_H - h - 4)
        self.ctx_rect = pygame.Rect(x, y, w, h)
        self.ctx_hover = -1
        self.ctx_items[3] = ("Efecto &CRT", "crt",
                             {"checked": self.app.crt_on})
        self.app.sound.play("menu")

    def _handle_ctx(self, e):
        r = self.ctx_rect
        items = self.ctx_items
        if e.type == pygame.MOUSEMOTION:
            self.ctx_hover = -1
            if r.collidepoint(e.pos):
                y = r.y + 3
                for i, it in enumerate(items):
                    hh = _menu_item_height(it)
                    if it is not None and \
                            pygame.Rect(r.x + 3, y, r.w - 6, hh).collidepoint(e.pos):
                        self.ctx_hover = i
                    y += hh
            return
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if not r.collidepoint(e.pos):
                self.ctx_rect = None
                return
            y = r.y + 3
            for i, it in enumerate(items):
                hh = _menu_item_height(it)
                if it is not None and \
                        pygame.Rect(r.x + 3, y, r.w - 6, hh).collidepoint(e.pos):
                    action = it[1]
                    self.ctx_rect = None
                    self.app.sound.play("click")
                    if action == "arrange":
                        self._build_icons()
                        self.app.toasts.show("escritorio",
                                             "iconos organizados con carino",
                                             icon="heart")
                    elif action == "refresh":
                        self.app.sound.play("tick")
                    elif action == "crt":
                        self.app.crt_on = not self.app.crt_on
                    elif action == "props":
                        self.open_properties()
                    return
                y += hh
            return

    # -------------------------------------------------- update/draw
    def update(self, dt):
        self.app.tooltips.update(dt)
        self._desktop_t += dt
        # el momento 12:14 (reloj real)
        self._check_moment()
        if self._moment is not None:
            self._moment.update(dt)
            if self._moment.done:
                self._moment = None
        # lluvia de celebracion: sigue cayendo unos segundos
        if self._celeb_t > 0.0:
            self._celeb_t -= dt
            self._celeb_acc += dt
            if self._celeb_acc >= 0.16:
                self._celeb_acc = 0.0
                self.heart_rain(3)
        for p in self.rain:
            p["t"] += dt
            p["y"] += p["vy"] * dt
            p["x"] += math.sin(p["t"] * 2 + p["sway"]) * 14 * dt
        self.rain = [p for p in self.rain if p["y"] < C.VH + 30]

    def draw(self, surf):
        surf.blit(self.app.images["wallpaper"], (0, 0))
        for icon in self.icons:
            icon.draw(surf, self.app.fonts)
        self.wm.draw(surf, self.app.fonts,
                     mouse_pos=self.app.to_virtual(pygame.mouse.get_pos()))
        # lluvia de corazones
        for p in self.rain:
            pixel_heart(surf, int(p["x"]), int(p["y"]), p["cell"], p["col"])
        self.taskbar.draw(surf, self.app.fonts, self)
        self.start_menu.draw(surf, self.app.fonts, self)
        if self.ctx_rect is not None:
            draw_menu_panel(surf, self.app.fonts, self.ctx_rect,
                            self.ctx_items, self.ctx_hover)
        self.app.tooltips.draw(surf, self.app.fonts)
        # el momento 12:14 va encima de todo (modal absoluto)
        if self._moment is not None:
            self._moment.draw(surf, self.app.fonts)


# ================================================================ apagado
class ShutdownBodyMixin:
    pass


class ShutdownDialog(UIWindow):
    """Dialogo clasico de apagado con radios estilo Win98."""

    def __init__(self, app, scene):
        self._scene = scene
        rect = pygame.Rect(0, 0, 420, 250)
        body = _ShutdownBody(app, scene)
        body._dlg = self
        super().__init__("__shutdown__", "Apagar HALF.YEAR", rect, body,
                         dialog=True, resizable=False)
        self.center()

    def center(self):
        self.rect.center = (C.VW // 2, (C.VH - C.TASKBAR_H) // 2)


class _ShutdownBody:
    """Cuerpo del dialogo de apagado (radios + botones)."""

    def __init__(self, app, scene):
        self.app = app
        self.scene = scene
        self.choice = 0        # 0 apagar, 1 reiniciar
        self.menus = []
        self.status = []
        self._btns = []

    def _options(self, rect):
        out = []
        y = rect.y + 80
        labels = ("Apagar el equipo",
                  "Reiniciar con mas amor",
                  "Suspender el corazon (imposible)")
        for i, label in enumerate(labels):
            out.append((i, label, pygame.Rect(rect.x + 40, y + i * 28, 26, 16)))
        return out

    def _buttons(self, rect):
        bw, bh = 92, 26
        x1 = rect.right - bw * 2 - 12
        y = rect.bottom - bh - 8
        return [pygame.Rect(x1, y, bw, bh),
                pygame.Rect(x1 + bw + 8, y, bw, bh)]

    def handle_event(self, e, rect):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for i, _l, r in self._options(rect):
                if r.collidepoint(e.pos):
                    self.choice = i
                    self.app.sound.play("click")
                    return True
            for j, r in enumerate(self._buttons(rect)):
                if r.collidepoint(e.pos):
                    self.app.sound.play("click")
                    self._run(j)
                    return True
        if e.type == pygame.KEYDOWN and e.key == pygame.K_RETURN:
            self._run(0)
            return True
        return False

    def _run(self, btn):
        wm = self.scene.wm
        dlg = getattr(self, "_dlg", None)
        if btn == 1:   # cancelar
            if dlg is not None:
                wm.close(dlg, animate=False)
            return
        if dlg is not None:
            wm.close(dlg, animate=False)
        if self.choice == 2:
            # suspender el corazon: imposible
            self.app.toasts.show("Suspender",
                                 "el corazon no se puede suspender: siempre activo",
                                 icon="heart")
            return
        if self.choice == 0:
            self.app.switch("off")
        else:
            boot = self.app.scenes["boot"]
            boot.set_stage("bios")
            boot._beeped = False
            self.app.switch("boot")

    def update(self, dt):
        pass

    def draw(self, surf, fonts, rect, focused):
        _ = focused
        from src.engine.gui import bevel as bv, push_button as pb, radio_box
        ch = C.CHROME
        pygame.draw.rect(surf, ch["FACE"], rect)
        # banner superior estilo Win98
        band = pygame.Rect(rect.x, rect.y, rect.w, 62)
        vgrad(surf, band, (255, 190, 215), (238, 120, 165))
        bv(surf, band, "thin_in")
        f1 = fonts[("ui_b", 17)]
        surf.blit(f1.render("Que quieres hacer?", True, (255, 255, 255)),
                  (rect.x + 46, rect.y + 12))
        f2 = fonts[("ui", 14)]
        surf.blit(f2.render("piensalo bien: hay recuerdos abiertos",
                            True, (255, 236, 244)), (rect.x + 46, rect.y + 36))
        icon = self.app.images.get("shutdown")
        if icon is not None:
            surf.blit(icon, (rect.x + 12, rect.y + 14))
        fm = fonts[("ui", 15)]
        for i, label, r in self._options(rect):
            radio_box(surf, r.centerx, r.centery, self.choice == i)
            surf.blit(fm.render(label, True, C.TEXT_DARK), (r.right + 6, r.y - 1))
        for j, (label, r) in enumerate(zip(("&Aceptar", "&Cancelar"),
                                           self._buttons(rect))):
            pb(surf, r, label, fonts, default=(j == 0))

"""Nucleo de HALF.YEAR: init, bucle principal, escalado y fullscreen."""
import os
import sys
from types import SimpleNamespace

import pygame

from src import config as C
from src.assets import ensure_assets
from src.engine.fonts import FontBook
from src.engine.gui import Toasts, Tooltips
from src.engine.saver import Screensaver
from src.engine.sound import SoundManager

PIXEL_ART = {"heart", "heart_big", "heart_taskbar", "flag", "volume",
             "volume_off", "info", "error", "warn", "question", "mail_toast",
             "folder", "help", "run", "shutdown", "settings", "find"}


def load_images():
    import os
    imgs = {}
    names = ["wallpaper", "heart", "heart_big", "heart_taskbar", "flag",
             "volume", "volume_off", "info", "error", "warn", "question",
             "mail_toast", "folder", "help", "run", "shutdown", "settings",
             "find"]
    from src.apps.registry import APPS
    names += [f"icon_{a['icon']}" for a in APPS]
    for name in names:
        p = os.path.join(C.IMG_DIR, f"{name}.png")
        if not os.path.exists(p):
            continue
        raw = pygame.image.load(p)
        key = name.replace("icon_", "")
        if name == "wallpaper":
            try:
                imgs[name] = raw.convert()
            except pygame.error:
                imgs[name] = raw
        else:
            try:
                imgs[key] = raw.convert_alpha()
            except pygame.error:
                imgs[key] = raw
    return imgs


def _crt_surface():
    """Overlay CRT: scanlines sutiles + vineta leve."""
    surf = pygame.Surface((C.VW, C.VH), pygame.SRCALPHA)
    for y in range(0, C.VH, 3):
        pygame.draw.rect(surf, (10, 2, 8, 16), (0, y, C.VW, 1))
    # vineta
    for i in range(26):
        a = int(1.1 * i)
        border = pygame.Rect(-i * 6, -i * 6, C.VW + i * 12, C.VH + i * 12)
        pygame.draw.rect(surf, (20, 4, 12, a), border, 6)
    return surf


class App:
    def __init__(self, headless=False):
        self.headless = headless
        pygame.display.init()
        pygame.font.init()
        try:
            pygame.mixer.init()
            self.audio_ok = True
        except pygame.error:
            self.audio_ok = False
        ensure_assets()
        self.fonts = FontBook()
        self.images = load_images()
        self.sound = SoundManager(enabled=self.audio_ok and not headless)
        self.toasts = Toasts(self.sound)
        self.tooltips = Tooltips()
        self.crt_on = True
        self.crt = _crt_surface()
        self.saver = Screensaver(self)
        self._idle = 0.0      # segundos sin input (para el salvapantallas)
        self.virtual = pygame.Surface((C.VW, C.VH))
        self.fit = pygame.Rect(0, 0, C.VW, C.VH)
        self._scale = 1.0
        self.fullscreen = False
        if not headless:
            self._set_mode()
        from src.scenes.boot import BootScene
        from src.scenes.desktop import DesktopScene
        from src.scenes.off import OffScene
        self.scenes = {"boot": BootScene(self), "desktop": DesktopScene(self),
                       "off": OffScene(self)}
        self.scene = self.scenes["boot"]
        self.clock = pygame.time.Clock()
        self.running = True

    # ------------------------------------------------------- display
    def _set_mode(self):
        if self.fullscreen:
            info = pygame.display.Info()
            self.display = pygame.display.set_mode(
                (info.current_w, info.current_h), pygame.FULLSCREEN)
        else:
            self.display = pygame.display.set_mode((C.VW, C.VH), pygame.RESIZABLE)
        pygame.display.set_caption("HALF.YEAR")
        try:
            pygame.display.set_icon(self.images["heart"])
        except Exception:
            pass
        self._compute_fit()

    def _compute_fit(self):
        dw, dh = self.display.get_size()
        scale = min(dw / C.VW, dh / C.VH)
        w, h = int(C.VW * scale), int(C.VH * scale)
        self.fit = pygame.Rect((dw - w) // 2, (dh - h) // 2, w, h)
        self._scale = w / C.VW

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        self._set_mode()

    def to_virtual(self, pos):
        return (int((pos[0] - self.fit.x) / self._scale),
                int((pos[1] - self.fit.y) / self._scale))

    def switch(self, name):
        self.scene = self.scenes[name]
        if hasattr(self.scene, "on_enter"):
            self.scene.on_enter()

    def save_screenshot(self):
        try:
            if getattr(sys, "frozen", False):
                base = os.path.dirname(sys.executable)
            else:
                base = C.ROOT_DIR
            folder = os.path.join(base, "screenshots")
            os.makedirs(folder, exist_ok=True)
            import time
            name = time.strftime("half-year-%Y%m%d-%H%M%S.png")
            path = os.path.join(folder, name)
            pygame.image.save(self.virtual, path)
            self.toasts.show("HALF.YEAR", f"captura guardada en {name}",
                             icon="heart")
        except Exception:
            self.toasts.show("HALF.YEAR", "no se pudo guardar la captura",
                             icon="error")

    # ------------------------------------------------------- eventos
    def _translate(self, e):
        if e.type == pygame.MOUSEWHEEL:
            pos = self.to_virtual(pygame.mouse.get_pos())
            return SimpleNamespace(type=e.type, y=e.y, x=e.x, pos=pos,
                                   button=0, buttons=(0, 0, 0), key=0, mod=0,
                                   unicode="")
        if e.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            pos = self.to_virtual(e.pos) if hasattr(e, "pos") else None
            return SimpleNamespace(
                type=e.type, pos=pos,
                button=getattr(e, "button", 0),
                buttons=getattr(e, "buttons", (0, 0, 0)),
                key=getattr(e, "key", 0), mod=getattr(e, "mod", 0),
                unicode="",
            )
        return e

    # ------------------------------------------------------- bucle
    def run(self):
        while self.running:
            dt = min(self.clock.tick(C.FPS) / 1000.0, 0.05)
            mouse = self.to_virtual(pygame.mouse.get_pos())
            for e in pygame.event.get():
                if self.saver.active:
                    # salvapantallas activo: cualquier input lo apaga
                    # (el evento se consume, no llega al escritorio)
                    if e.type == pygame.QUIT:
                        self.running = False
                    else:
                        self.saver.dismiss()
                        self._idle = 0.0
                    continue
                self._idle = 0.0
                if e.type == pygame.QUIT:
                    self.running = False
                elif e.type == pygame.KEYDOWN:
                    if e.key == pygame.K_F11 or (
                            e.key == pygame.K_RETURN and e.mod & pygame.KMOD_ALT):
                        self.toggle_fullscreen()
                        continue
                    if e.key == pygame.K_F12:
                        self.save_screenshot()
                        continue
                    if e.key == pygame.K_F8:
                        self.crt_on = not self.crt_on
                        self.sound.play("click")
                        continue
                    if e.key == pygame.K_ESCAPE:
                        desk = self.scenes.get("desktop")
                        if self.scene is desk:
                            # el momento 12:14 tiene prioridad absoluta
                            if desk.moment_active():
                                desk._moment.done = True
                                self.sound.play("close")
                                continue
                            if desk.start_menu.open:
                                desk.start_menu.close()
                                continue
                            if desk.wm.menu.open:
                                desk.wm.menu.close()
                                continue
                            if desk.wm.modal is not None:
                                desk.wm.close(desk.wm.modal, animate=False)
                                continue
                        if self.scene is self.scenes.get("boot"):
                            self.scenes["boot"].skip_all()
                            continue
                        wm = getattr(self.scene, "wm", None)
                        if wm is not None and wm.focused is not None:
                            self.scene.handle_event(SimpleNamespace(
                                type=pygame.KEYDOWN, key=pygame.K_ESCAPE,
                                mod=0, unicode=""))
                            wm.close(wm.focused)
                            continue
                        if not self.fullscreen:
                            self.running = False
                            continue
                elif e.type == pygame.VIDEORESIZE:
                    self._compute_fit()
                    continue
                self.scene.handle_event(self._translate(e))
            self.scene.update(dt)
            if hasattr(self.scene, "wm"):
                self.scene.wm.update(dt, mouse)
            self.scene.draw(self.virtual)
            self._finish_frame(dt)
            if not self.headless:
                scaled = pygame.transform.smoothscale(
                    self.virtual, (self.fit.w, self.fit.h))
                self.display.fill(C.BLACK)
                self.display.blit(scaled, self.fit.topleft)
                pygame.display.flip()

    def _finish_frame(self, dt):
        """Capas finales comunes a run() y step(): toasts, salvapantallas, CRT."""
        self.toasts.update(dt)
        if self.scene is not self.scenes.get("off"):
            self.toasts.draw(self.virtual, self.fonts, self.images)
        # salvapantallas: solo en el escritorio y sin input reciente
        if self.scene is self.scenes.get("desktop"):
            self._idle += dt
            if not self.saver.active and self._idle >= C.SAVER_IDLE:
                self.saver.activate()
        if self.saver.active:
            self.saver.update(dt)
            self.saver.draw(self.virtual)
        if self.crt_on and self.scene is not self.scenes.get("off"):
            self.virtual.blit(self.crt, (0, 0))

    # ------------------------------------------------------- util para pruebas
    def step(self, frames):
        """Avanza n frames sin eventos (para capturas headless)."""
        dt = 1 / C.FPS
        mouse = self.to_virtual(pygame.mouse.get_pos()) if not self.headless \
            else (0, 0)
        for _ in range(frames):
            self.scene.update(dt)
            if hasattr(self.scene, "wm"):
                self.scene.wm.update(dt, mouse)
            self.scene.draw(self.virtual)
            self._finish_frame(dt)

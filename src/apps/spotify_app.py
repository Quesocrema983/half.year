"""Spotify.exe — reproductor de epoca (linea Winamp) en rosa y verde.

LCD con marquesina, ecualizador LED con picos, vinilo girando, playlist
con doble clic, botones de transporte clasicos, sonido de interfaz y
boton para abrir la playlist real en el navegador (spotify_url de
content/playlist.json).
"""
import math
import os
import random
import webbrowser

import pygame

from src import config as C
from src.content import load_playlist, load_playlist_meta
from src.engine.gui import (AppBody, VScroll, bevel, mix, push_button, trunc,
                            vgrad, wrap_text)


def _fmt(sec):
    if sec is None:
        return "--:--"
    sec = int(sec)
    return f"{sec // 60}:{sec % 60:02d}"


def _duration_of(path):
    try:
        from mutagen import File as MFile
        mf = MFile(path)
        if mf is not None and mf.info is not None:
            return int(mf.info.length)
    except Exception:
        pass
    return None


def make_vinyl(size=196):
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    cx = cy = size / 2
    r = size / 2 - 2
    pygame.draw.circle(s, (12, 12, 14), (cx, cy), r)
    pygame.draw.circle(s, (36, 36, 42), (cx, cy), r, 2)
    for i in range(int(r - 8), int(size * 0.19), -4):
        col = (30, 30, 34) if i % 8 else (22, 22, 26)
        pygame.draw.circle(s, col, (cx, cy), i, 1)
    pygame.draw.arc(s, (120, 120, 132), pygame.Rect(cx - r + 8, cy - r + 8,
                                                    size - 16, size - 16),
                    math.pi * 1.08, math.pi * 1.92, 4)
    pygame.draw.arc(s, (70, 70, 80), pygame.Rect(cx - r + 14, cy - r + 14,
                                                 size - 28, size - 28),
                    math.pi * 0.15, math.pi * 0.75, 2)
    lab = size * 0.175
    pygame.draw.circle(s, (150, 30, 90), (cx, cy), lab)
    pygame.draw.circle(s, (222, 42, 110), (cx, cy), lab - 3)
    pygame.draw.circle(s, (110, 16, 60), (cx, cy), lab, 2)
    heart_col, hi = (255, 170, 205), (255, 220, 235)
    s2 = lab * 0.95
    pts = []
    for i in range(40):
        t = 2 * math.pi * i / 40
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * s2 / 26, cy - y * s2 / 26 + s2 * 0.08))
    pygame.draw.polygon(s, heart_col, pts)
    pygame.draw.polygon(s, hi, [(px - 1, py - 1) for px, py in pts[:12]])
    pygame.draw.circle(s, (16, 16, 18), (cx, cy), 5)
    pygame.draw.circle(s, (60, 60, 64), (cx, cy), 5, 1)
    return s


class SpotifyBody(AppBody):
    def __init__(self, app):
        super().__init__(app)
        self.tracks = load_playlist()
        self.paths = []
        for t in self.tracks:
            fn = t.get("file") or ""
            p = C.content_path("music", fn) if fn else ""
            self.paths.append(p if fn and os.path.exists(p) else None)
        self.durs = [_duration_of(p) if p else None for p in self.paths]
        self.index = 0
        self.playing = False
        self.paused = False
        self.pos_ms = 0.0
        self.audio_ok = getattr(app, "audio_ok", False)
        self.angle = 0.0
        self.eq = [3.0] * 16
        self.peaks = [0.0] * 16
        self.eq_t = 0.0
        self.hover_row = None
        self.sel_row = 0
        self.scroll = VScroll()
        self._rect = None
        self.volume = 0.8
        self.shuffle = False
        self.show_vis = True
        self._hover_ctrl = None
        self._drag_seek = False
        self._last_click_row = (0.0, -1)
        self.marquee_x = 0.0
        self._vinyl_img_cache = make_vinyl(196)
        meta = load_playlist_meta()
        self.playlist_name = meta.get("name") or "playlist del mes 6"
        self.spotify_url = (meta.get("spotify_url") or "").strip()
        self._hover_link = False
        arch = []
        if self.spotify_url:
            arch.append(("&Abrir en Spotify real...", "open_spotify"))
            arch.append(None)
        arch.append(("&Cerrar", "__close__"))
        self.menus = [
            ("&Archivo", arch),
            ("&Reproduccion", [
                ("&Reproducir / Pausa", "play"),
                ("&Siguiente cancion", "next"),
                ("&Anterior cancion", "prev"),
                None,
                ("&Aleatorio", "shuffle", {"checked": lambda: self.shuffle}),
            ]),
            ("&Ver", [("&Visualizador", "vis", {"checked": lambda: self.show_vis})]),
            ("A&yuda", [("&Acerca de Spotify...", "about")]),
        ]
        self.status = ["detenido"]

    # ------------------------------------------------------------ audio
    def wm(self):
        return self.app.scenes.get("desktop").wm

    def on_menu(self, action):
        if action == "open_spotify":
            self._open_real()
        elif action == "play":
            self.pause() if (self.playing and not self.paused) else self.play()
            self.sfx("click")
        elif action == "next":
            self.next_track(1)
        elif action == "prev":
            self.next_track(-1)
        elif action == "shuffle":
            self.shuffle = not self.shuffle
        elif action == "vis":
            self.show_vis = not self.show_vis
        elif action == "about":
            self.wm().message_box(
                self.app, "Acerca de Spotify",
                ["Spotify edicion 6 meses  ·  build 12.12.2026",
                 "",
                 "reproductor compatible con vinilos, mariposas",
                 "y la cancion que siempre cantas mal.",
                 "",
                 "nota: la playlist se actualiza solo cada 6 meses."],
                icon="spotify", buttons=(("&Aceptar", "ok"),))

    def _open_real(self):
        """Abre la playlist real en el navegador predeterminado."""
        self.sfx("click")
        if not self.spotify_url:
            return
        try:
            webbrowser.open(self.spotify_url)
            self.app.toasts.show("Spotify",
                                 "abriendo nuestra playlist real...",
                                 icon="spotify")
        except Exception:
            self.wm().message_box(
                self.app, "Spotify",
                ["No se pudo abrir el navegador.",
                 "",
                 "La playlist real vive en:",
                 self.spotify_url],
                icon="error", buttons=(("&Aceptar", "ok"),))

    def _load(self, i):
        p = self.paths[i]
        if not p or not self.audio_ok:
            self.playing = False
            return
        try:
            pygame.mixer.music.load(p)
            pygame.mixer.music.set_volume(self.volume)
            self.pos_ms = 0.0
        except Exception:
            self.playing = False

    def play(self):
        if not self.audio_ok or self.paths[self.index] is None:
            return
        if not self.playing:
            self._load(self.index)
            pygame.mixer.music.play()
            self.playing = True
            self.paused = False
        elif self.paused:
            pygame.mixer.music.unpause()
            self.paused = False

    def pause(self):
        if self.playing and not self.paused:
            pygame.mixer.music.pause()
            self.paused = True

    def stop_all(self):
        if self.audio_ok:
            try:
                pygame.mixer.music.stop()
            except Exception:
                pass
        self.playing = False
        self.paused = False

    def next_track(self, step=1):
        if self.shuffle and len(self.tracks) > 1:
            cand = self.index
            while cand == self.index:
                cand = random.randrange(len(self.tracks))
            self.index = cand
        else:
            self.index = (self.index + step) % len(self.tracks)
        self._ensure_visible(self.index)
        self.stop_all()
        self.pos_ms = 0.0
        self.sfx("tick")
        if self.audio_ok and self.paths[self.index] is not None:
            self.play()

    def update(self, dt):
        speed = 42.0 if (self.playing and not self.paused) else 8.0
        self.angle = (self.angle + speed * dt) % 360
        self.eq_t += dt
        self.marquee_x += (26 if self.playing and not self.paused else 8) * dt
        if self.eq_t > 0.10:
            self.eq_t = 0.0
            for i in range(len(self.eq)):
                if self.playing and not self.paused:
                    self.eq[i] = random.uniform(5, 44)
                else:
                    self.eq[i] = random.uniform(1.5, 5)
                self.peaks[i] = max(self.eq[i], self.peaks[i] - 22 * 0.10)
        if self.playing and not self.paused:
            self.pos_ms += dt * 1000
            total = self.durs[self.index]
            if total and self.pos_ms / 1000 >= total:
                self.next_track(1)
            try:
                real = pygame.mixer.music.get_pos()
                if real > 0:
                    self.pos_ms = max(self.pos_ms, real)
            except Exception:
                pass

    def _seek_frac(self, rect, x):
        total = self.durs[self.index]
        if not total or not self.audio_ok:
            return
        frac = max(0.0, min(1.0, (x - rect.x) / max(1, rect.w)))
        try:
            pygame.mixer.music.set_pos(frac * total)
            self.pos_ms = frac * total * 1000
        except Exception:
            pass

    # ------------------------------------------------------------ layout
    def _lcd_rect(self, rect):
        return pygame.Rect(rect.x + 10, rect.y + 8, rect.w - 20, 64)

    def _vinyl_rect(self, rect):
        return pygame.Rect(rect.x + 22, rect.y + 150, 196, 196)

    def _seek_rect(self, rect):
        return pygame.Rect(rect.x + 12, rect.bottom - 96, rect.w - 24, 10)

    def _vol_rect(self, rect):
        return pygame.Rect(rect.x + 12, rect.bottom - 74, 130, 8)

    def _ctrl_rects(self, rect):
        cy = rect.bottom - 38
        cx = rect.right - 20
        out = {
            "next": pygame.Rect(cx - 40, cy, 38, 26),
            "stop": pygame.Rect(cx - 82, cy, 38, 26),
            "play": pygame.Rect(cx - 124, cy, 38, 26),
            "prev": pygame.Rect(cx - 166, cy, 38, 26),
        }
        return out

    def _link_rect(self, rect):
        """Boton "Abrir en Spotify real" (solo si hay spotify_url)."""
        if not self.spotify_url:
            return None
        return pygame.Rect(rect.x + 12, rect.bottom - 40, 196, 28)

    ROW_H = 32

    def _list_rect(self, rect):
        """Zona visible de la lista (bajo la cabecera, sobre la barra)."""
        return pygame.Rect(rect.x + 232, rect.y + 148, rect.w - 268,
                           rect.bottom - 108 - (rect.y + 148))

    def _sb_rect(self, rect):
        lst = self._list_rect(rect)
        return pygame.Rect(lst.right + 6, lst.y, VScroll.ARROW, lst.h)

    def _rows(self, rect):
        """Filas desplazadas por el scroll; solo se dibujan y clican las
        que caen dentro de _list_rect."""
        lst = self._list_rect(rect)
        out = []
        for i in range(len(self.tracks)):
            y = lst.y + i * self.ROW_H - self.scroll.pos
            out.append((i, pygame.Rect(lst.x, y, lst.w, 30)))
        return out

    def _row_visible(self, rect, r):
        lst = self._list_rect(rect)
        return r.y >= lst.y - 1 and r.bottom <= lst.bottom + 1

    def _ensure_visible(self, i):
        """Mueve el scroll hasta que la pista i quede a la vista."""
        if self._rect is None or not self.tracks:
            return
        lst = self._list_rect(self._rect)
        y0 = i * self.ROW_H
        if y0 < self.scroll.pos:
            self.scroll.pos = y0
        elif y0 + self.ROW_H > self.scroll.pos + lst.h:
            self.scroll.pos = y0 + self.ROW_H - lst.h
        self.scroll.clamp()

    # ------------------------------------------------------------ eventos
    def handle_event(self, e, rect):
        link = self._link_rect(rect)
        # ---- scrollbar de la playlist (rueda, flechas, arrastre)
        sb = self._sb_rect(rect)
        self.scroll.set_metrics(len(self.tracks) * self.ROW_H,
                                self._list_rect(rect).h)
        if e.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEMOTION,
                      pygame.MOUSEBUTTONUP):
            if sb.collidepoint(getattr(e, "pos", (0, 0))) or \
                    getattr(self.scroll, "_drag", False):
                if self.scroll.handle_event(e, sb):
                    return True
        if e.type == pygame.MOUSEWHEEL:
            self.scroll.handle_event(e, sb)
            return True
        if e.type == pygame.MOUSEMOTION:
            self._hover_link = bool(link and link.collidepoint(e.pos))
            self._hover_ctrl = None
            for name, r in self._ctrl_rects(rect).items():
                if r.collidepoint(e.pos):
                    self._hover_ctrl = name
            self.hover_row = None
            for i, r in self._rows(rect):
                if self._row_visible(rect, r) and r.collidepoint(e.pos):
                    self.hover_row = i
                    break
            if self._drag_seek:
                self._seek_frac(self._seek_rect(rect), e.pos[0])
            return False
        if e.type == pygame.MOUSEBUTTONUP:
            self._drag_seek = False
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if link and link.collidepoint(e.pos):
                self._open_real()
                return True
            for i, r in self._rows(rect):
                if self._row_visible(rect, r) and r.collidepoint(e.pos):
                    now = pygame.time.get_ticks() / 1000.0
                    self.sel_row = i
                    if (self._last_click_row[1] == i and
                            now - self._last_click_row[0] < 0.4):
                        if i != self.index:
                            self.index = i
                            self.stop_all()
                            self.pos_ms = 0.0
                        self.play()
                        self._ensure_visible(i)
                        self._last_click_row = (0.0, -1)
                    else:
                        self._last_click_row = (now, i)
                        self.sfx("tick")
                    return True
            for name, r in self._ctrl_rects(rect).items():
                if r.collidepoint(e.pos):
                    self.sfx("click")
                    if name == "prev":
                        self.next_track(-1)
                    elif name == "play":
                        self.pause() if (self.playing and not self.paused) \
                            else self.play()
                    elif name == "stop":
                        self.stop_all()
                    elif name == "next":
                        self.next_track(1)
                    return True
            seek = self._seek_rect(rect)
            if seek.inflate(0, 8).collidepoint(e.pos):
                self._drag_seek = True
                self._seek_frac(seek, e.pos[0])
                return True
            vol = self._vol_rect(rect)
            if vol.inflate(0, 10).collidepoint(e.pos):
                frac = max(0.0, min(1.0, (e.pos[0] - vol.x) / max(1, vol.w)))
                self.volume = frac
                if self.audio_ok:
                    try:
                        pygame.mixer.music.set_volume(frac)
                    except Exception:
                        pass
                self.sfx("tick")
                return True
        return False

    # ------------------------------------------------------------ dibujo
    def _lcd_panel(self, surf, fonts, rect):
        lcd = self._lcd_rect(rect)
        # panel hundido oscuro
        pygame.draw.rect(surf, (58, 10, 34), lcd)
        bevel(surf, lcd, "in", 1,
              colors=dict(HL=(255, 120, 170), LT=(120, 30, 70),
                          FACE=(20, 8, 16), SH=(90, 20, 60), DK=(40, 6, 24)))
        inner = lcd.inflate(-4, -4)
        pygame.draw.rect(surf, (26, 8, 20), inner)
        fm = fonts[("mono_b", 15)]
        fs = fonts[("mono", 13)]
        tr = self.tracks[self.index] if self.tracks else \
            {"title": "", "artist": ""}
        title = f"{tr.get('title', '')}"
        # marquesina
        tw = fm.size(title)[0]
        maxw = inner.w - 130
        if tw > maxw:
            txt = title + "   ***   "
            tw2 = fm.size(txt)[0]
            x = inner.x + 8 - (self.marquee_x % tw2)
            clip = surf.get_clip()
            surf.set_clip(pygame.Rect(inner.x + 6, inner.y + 4, maxw + 4, 20))
            xx = x
            while xx < inner.x + maxw + 10:
                surf.blit(fm.render(txt, True, (255, 130, 180)), (xx, inner.y + 5))
                xx += tw2
            surf.set_clip(clip)
        else:
            surf.blit(fm.render(title, True, (255, 130, 180)),
                      (inner.x + 8, inner.y + 5))
        surf.blit(fs.render("MES 6", True, (255, 90, 140)),
                  (inner.right - 64, inner.y + 5))
        surf.blit(fs.render(trunc(fs, self.playlist_name, inner.w - 150),
                            True, (255, 170, 200)),
                  (inner.x + 8, inner.y + 26))
        cur = self.pos_ms / 1000
        time_txt = f"{_fmt(cur)} / {_fmt(self.durs[self.index])}"
        surf.blit(fs.render(time_txt, True, (255, 170, 200)),
                  (inner.right - 130, inner.y + 26))
        surf.blit(fs.render("320 kbps · 44 kHz · stereo · amor sin perdida",
                            True, (200, 90, 130)), (inner.x + 8, inner.y + 45))
        st = "REPRODUCIENDO" if self.playing and not self.paused else \
            ("PAUSA" if self.paused else "DETENIDO")
        if int(pygame.time.get_ticks() * 0.003) % 2 == 0 or not self.playing:
            surf.blit(fs.render(st, True, (120, 220, 140)),
                      (inner.right - 92, inner.y + 45))

    def _draw_eq(self, surf, rect):
        if not self.show_vis:
            return
        bx, by = rect.x + 236, rect.y + 76
        for i, h in enumerate(self.eq):
            x = bx + i * 13
            # columna LED
            for seg in range(10):
                y = by + 44 - seg * 5
                on = h / 44 * 10 > seg
                col = (50, 20, 40)
                if on:
                    if seg >= 8:
                        col = (255, 120, 170)
                    elif seg >= 5:
                        col = (255, 60, 130)
                    else:
                        col = (190, 30, 100)
                pygame.draw.rect(surf, col, (x, y, 10, 4))
            # pico
            py = by + 44 - int(self.peaks[i] / 44 * 10) * 5
            pygame.draw.rect(surf, (255, 220, 240), (x, py - 1, 10, 2))

    def _vinyl_at(self, surf, rect):
        r = self._vinyl_rect(rect)
        # plato hundido tras el vinilo
        plate = r.inflate(16, 16)
        pygame.draw.rect(surf, (24, 10, 18), plate)
        bevel(surf, plate, "in", 1,
              colors=dict(HL=(150, 80, 110), LT=(64, 28, 44),
                          FACE=(30, 14, 24), SH=(90, 20, 60), DK=(12, 4, 10)))
        img = pygame.transform.rotate(self._vinyl, self.angle)
        surf.blit(img, img.get_rect(center=r.center))

    def draw(self, surf, fonts, rect, focused):
        _ = focused
        self._rect = rect
        # fondo metal oscuro
        vgrad(surf, rect, (40, 20, 34), (16, 8, 14))
        pygame.draw.line(surf, (90, 40, 66), (rect.x, rect.y),
                         (rect.right, rect.y))
        self._vinyl = self._vinyl_img_cache
        self._lcd_panel(surf, fonts, rect)
        self._draw_eq(surf, rect)
        self._vinyl_at(surf, rect)
        tr = self.tracks[self.index] if self.tracks else {"artist": ""}
        f_a = fonts[("ui", 14)]
        artist = tr.get("artist", "")
        surf.blit(f_a.render(artist[:26], True, (255, 190, 215)),
                  (rect.x + 24, rect.y + 352))
        if self.paths[self.index] is None:
            surf.blit(fonts[("ui", 12)].render(
                "mp3 pendiente en content/music/", True, (255, 120, 120)),
                (rect.x + 24, rect.y + 372))

        # ---- playlist estilo LCD
        f_ph = fonts[("ui_b", 13)]
        surf.blit(f_ph.render("PLAYLIST", True, (255, 130, 180)),
                  (rect.x + 236, rect.y + 130))
        f_cnt = fonts[("ui", 12)]
        surf.blit(f_cnt.render(f"{len(self.tracks)} canciones", True,
                               (200, 110, 140)),
                  (rect.x + 236 + 92, rect.y + 131))
        f_row = fonts[("mono", 13)]
        f_rowb = fonts[("mono_b", 13)]
        dark = dict(HL=(200, 120, 150), LT=(120, 50, 80), FACE=(52, 22, 42),
                    SH=(20, 6, 16), DK=(12, 4, 10))
        lst = self._list_rect(rect)
        self.scroll.set_metrics(len(self.tracks) * self.ROW_H, lst.h)
        clip = surf.get_clip()
        surf.set_clip(lst)
        for i, r in self._rows(rect):
            if not self._row_visible(rect, r):
                continue
            sel = (i == self.index)
            hov = (i == self.hover_row)
            if sel:
                pygame.draw.rect(surf, (120, 20, 70), r)
                pygame.draw.rect(surf, (255, 90, 150), r, 1)
            elif hov:
                pygame.draw.rect(surf, (54, 22, 44), r)
            num = f_rowb.render(f"{i + 1:02d}", True,
                                (255, 130, 180) if sel else (170, 90, 120))
            surf.blit(num, (r.x + 8, r.centery - num.get_height() // 2))
            label = self.tracks[i].get("title", "")
            if f_row.size(label)[0] > r.w - 110:
                while label and f_row.size(label + "...")[0] > r.w - 110:
                    label = label[:-1]
                label += "..."
            surf.blit(f_row.render(label, True,
                                   (255, 220, 235) if sel else (210, 160, 185)),
                      (r.x + 38, r.centery - 13))
            surf.blit(f_cnt.render(trunc(f_cnt,
                                         self.tracks[i].get("artist", ""),
                                         r.w - 84), True, (160, 100, 130)),
                      (r.x + 38, r.y + 17))
            surf.blit(f_cnt.render(_fmt(self.durs[i]), True,
                                   (255, 130, 180) if sel else (150, 90, 120)),
                      (r.right - 42, r.centery - 7))
        surf.set_clip(clip)
        # scrollbar clasica (solo si la lista no entra)
        if len(self.tracks) * self.ROW_H > lst.h:
            self.scroll.draw(surf, self._sb_rect(rect), colors=dark)

        # ---- barra inferior
        bar = pygame.Rect(rect.x, rect.bottom - 106, rect.w, 106)
        pygame.draw.rect(surf, (14, 6, 12), bar)
        pygame.draw.line(surf, (70, 30, 54), (bar.x, bar.y), (bar.right, bar.y))

        seek = self._seek_rect(rect)
        pygame.draw.rect(surf, (40, 16, 32), seek)
        pygame.draw.rect(surf, (90, 40, 66), seek, 1)
        total = self.durs[self.index]
        frac = (self.pos_ms / 1000 / total) if total else 0.0
        if frac > 0:
            pygame.draw.rect(surf, (255, 90, 150),
                             (seek.x + 2, seek.y + 2,
                              max(2, int((seek.w - 4) * min(1, frac))),
                              seek.h - 4))
        # el tiempo ya vive en el LCD; la barra queda limpia

        # volumen
        vol = self._vol_rect(rect)
        surf.blit(fonts[("ui", 13)].render("VOL", True, (200, 110, 140)),
                  (vol.x, vol.y - 2))
        vx = vol.right + 10
        pygame.draw.rect(surf, (40, 16, 32), vol)
        pygame.draw.rect(surf, (90, 40, 66), vol, 1)
        pygame.draw.rect(surf, (255, 90, 150),
                         (vol.x + 1, vol.y + 1, int((vol.w - 2) * self.volume),
                          vol.h - 2))

        # controles clasicos
        ch = C.CHROME
        for name, r in self._ctrl_rects(rect).items():
            hov = self._hover_ctrl == name
            pygame.draw.rect(surf, dark["FACE"], r)
            bevel(surf, r, "out" if not hov else "out", 1, colors=dark)
            col = (255, 150, 190) if hov else (230, 130, 170)
            cxx, cyy = r.centerx, r.centery
            if name == "prev":
                for k in range(2):
                    ox = cxx - 8 + k * 6
                    for j in range(4):
                        pygame.draw.line(surf, col,
                                         (ox + 3 - j, cyy - 4 + j),
                                         (ox + 3 - j, cyy + 4 - j))
            elif name == "play":
                for j in range(5):
                    pygame.draw.line(surf, col, (cxx - 2 + j, cyy - 5 + j),
                                     (cxx - 2 + j, cyy + 5 - j))
            elif name == "stop":
                pygame.draw.rect(surf, col, (cxx - 4, cyy - 4, 9, 9))
            elif name == "next":
                for k in range(2):
                    ox = cxx - 2 + k * 6
                    for j in range(4):
                        pygame.draw.line(surf, col,
                                         (ox + j, cyy - 4 + j),
                                         (ox + j, cyy + 4 - j))

        # boton: abrir la playlist real en el navegador
        link = self._link_rect(rect)
        if link is not None:
            icon = self.images.get("spotify")
            if icon is not None:
                icon = pygame.transform.scale(icon, (16, 16))
            push_button(surf, link, trunc(fonts[("ui_b", 13)],
                                          "Abrir en Spotify real", 150),
                        fonts,
                        text_color=(255, 195, 220) if self._hover_link
                        else (232, 150, 190),
                        kind="ui", size=13, colors=dark,
                        text_align="left", icon=icon)

        # estado
        if self.playing and not self.paused:
            st = "REPRODUCIENDO"
        elif self.paused:
            st = "PAUSA"
        else:
            st = "DETENIDO"
        self.status = [st,
                       f"vol {int(self.volume * 100)}%",
                       f"cancion {self.index + 1}/{len(self.tracks)}"]

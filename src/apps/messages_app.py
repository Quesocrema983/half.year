"""Messages.exe — los recuerdos guardados, estilo messenger de epoca.

Dos vistas en pestañas (si hay capturas en content/screenshots/):
- Recuerdos: burbujas de chat, tarjetas de recuerdo y notas adheridas.
- Capturas reales: las capturas de verdad del chat, ordenadas por fecha,
  con lista de fechas y visor con scroll (como desplazar el chat real).
"""
import pygame

from src import config as C
from src.content import fecha_es, load_messages, load_screenshots
from src.engine.fonts import emoji_sprite
from src.engine.gui import (AppBody, VScroll, bevel, draw_heart, mix,
                            paper_shadow, push_button, trunc, vgrad,
                            wrap_text)

F_TXT = ("ui", 16)
F_DATE = ("ui", 13)
F_NOTE = ("ui", 14)
F_SMALL = ("ui", 12)

HEAD_H = 62
TAB_H = 24
ROW_H = 34


class MessagesBody(AppBody):
    def __init__(self, app):
        super().__init__(app)
        self.messages = load_messages()
        self.shots = load_screenshots()
        self.tab = "recuerdos"
        self.shot_index = 0
        self.shot_bar = VScroll()
        self.list_off = 0
        self._img = None
        self._img_key = None
        self._hover = None          # ("row", i) | ("btn", k) | ("tab", key)
        self.scroll_bar = VScroll()
        self.flash = None
        self.cache = None
        self.cache_w = None
        self.notified = False
        ver = [("&Refrescar", "refresh")]
        if self.shots:
            ver = [
                ("&Recuerdos", "tab_recuerdos",
                 {"checked": lambda: self.tab == "recuerdos"}),
                ("&Capturas reales", "tab_shots",
                 {"checked": lambda: self.tab == "shots"}),
                None,
            ] + ver
        self.menus = [
            ("&Archivo", [("&Cerrar", "__close__")]),
            ("&Ver", ver),
            ("A&yuda", [("&Acerca de Messages...", "about")]),
        ]
        self.status = [f"{len(self.messages)} mensajes guardados",
                       "en linea desde 12.06.2026"]

    # ------------------------------------------------------------ menu
    def on_menu(self, action):
        if action == "tab_recuerdos":
            self.tab = "recuerdos"
            self.sfx("click")
        elif action == "tab_shots":
            self.tab = "shots"
            self.sfx("click")
        elif action == "refresh":
            self.messages = load_messages()
            self.shots = load_screenshots()
            self.shot_index = min(self.shot_index, max(0, len(self.shots) - 1))
            self.cache = None
            self.flash = None
            self._img_key = None
            self.sfx("notify")
            self.app.toasts.show("Messages", "recuerdos recargados del corazon",
                                 icon="heart")
        elif action == "about":
            lineas = ["Messages de HALF.YEAR  ·  version 6.0", "",
                      "aqui viven los recuerdos que no se quieren borrar.",
                      "las frases rosadas de la carta apuntan aqui."]
            if self.shots:
                lineas += ["",
                           f"pestana Capturas reales: {len(self.shots)} "
                           "conversaciones de verdad."]
            self.wm().message_box(self.app, "Acerca de Messages", lineas,
                                  icon="messages", buttons=(("&Aceptar", "ok"),))

    def wm(self):
        return self.app.scenes.get("desktop").wm

    # ------------------------------------------------------------ layout comun
    def _top(self):
        """Borde superior del area de contenido (bajo header/pestañas)."""
        return HEAD_H + (TAB_H if self.shots else 0)

    def _tab_rects(self, rect):
        """Pestañas estilo Win98 (la activa es 2px mas alta y 'conecta')."""
        fb = self.fonts[("ui_b", 13)]
        out = []
        x = rect.x + 8
        labels = [("recuerdos", "Recuerdos")]
        if self.shots:
            labels.append(("shots", "Capturas reales"))
        for key, label in labels:
            w = fb.size(label)[0] + 26
            out.append((key, label, pygame.Rect(x, rect.y + HEAD_H + 2, w, 22)))
            x += w + 2
        return out

    # ------------------------------------------------------------ recuerdos
    def _layout(self, w):
        if self.cache is not None and self.cache_w == w:
            return self.cache
        f = self.fonts
        f_txt = f[F_TXT]
        f_note = f[F_NOTE]
        card_w = min(w - 90, 410)
        items = []
        y = 14
        last_date = None
        for m in self.messages:
            if m["date"] != last_date:
                tw = f[F_DATE].size(m["date"])[0]
                items.append(dict(kind="date", text=m["date"], y=y,
                                  w=tw + 30, h=17))
                y += 28
                last_date = m["date"]
            if m["from"] == "recuerdo":
                lines = wrap_text(f_txt, m["text"], card_w - 70)
                h = 52 + 22 * len(lines) + 34
                items.append(dict(kind="memory", m=m, lines=lines, y=y, h=h,
                                  w=card_w))
                y += h + 10
            else:
                max_b = min(w - 130, 340)
                lines = wrap_text(f_txt, m["text"], max_b - 30)
                bw = max(f_txt.size(ln)[0] for ln in lines) + 30
                bh = 14 + 22 * len(lines)
                items.append(dict(kind="msg", m=m, lines=lines, y=y, h=bh,
                                  w=min(bw, max_b), mine=(m["from"] == "tu")))
                # el badge de reaccion sobresale por abajo: aire extra
                y += bh + (16 if m.get("reaction") else 10)
            if m.get("note"):
                nw = card_w - 30
                nlines = wrap_text(f_note, m["note"], nw - 28)
                nh = 22 + 18 * len(nlines)
                items.append(dict(kind="note", m=m, lines=nlines, y=y, h=nh,
                                  w=nw))
                y += nh + 10
        y += 14
        self.cache = (items, y)
        self.cache_w = w
        return self.cache

    def _item_rect(self, it, w):
        if it["kind"] == "date":
            return pygame.Rect(w // 2 - it["w"] // 2, it["y"], it["w"], it["h"])
        if it["kind"] == "msg":
            x = w - 22 - it["w"] if it["mine"] else 22
        else:
            x = w // 2 - it["w"] // 2
        return pygame.Rect(x, it["y"], it["w"], it["h"])

    def goto_message(self, msg_id):
        self.tab = "recuerdos"
        w = 590
        items, total = self._layout(w)
        for it in items:
            if it["kind"] == "memory" and it["m"]["id"] == msg_id:
                self.scroll_bar.set_metrics(total, 380)
                self.scroll_bar.pos = max(0.0, it["y"] - 90)
                self.flash = (msg_id, 2.4)
                self.sfx("ding")
                return

    def update(self, dt):
        if not self.notified:
            self.notified = True
            self.sfx("notify")
        if self.flash:
            mid, t = self.flash
            t -= dt
            self.flash = (mid, t) if t > 0 else None

    # ------------------------------------------------------------ capturas
    def _shot_layout(self, rect):
        """(lista, marco, tira_caption, visor, scrollbar_imagen)."""
        top = rect.y + self._top()
        bottom = rect.bottom - 32
        list_r = pygame.Rect(rect.x + 8, top + 4, 150, bottom - (top + 4))
        frame = pygame.Rect(list_r.right + 8, top + 4,
                            rect.right - 8 - (list_r.right + 8),
                            list_r.h)
        strip = pygame.Rect(frame.x, frame.bottom + 4, frame.w, 22)
        view = pygame.Rect(frame.x + 6, frame.y + 6,
                           frame.w - 12 - 18, frame.h - 12)
        sbar = pygame.Rect(frame.right - 18, frame.y + 4, 16, frame.h - 8)
        return list_r, frame, strip, view, sbar

    def _list_rows(self, rect):
        list_r, _f, _s, _v, _b = self._shot_layout(rect)
        n = len(self.shots)
        visible = max(1, list_r.h // ROW_H)
        self.list_off = max(0, min(self.list_off, max(0, n - visible)))
        out = []
        for i in range(n):
            y = list_r.y + 2 + (i - self.list_off) * ROW_H
            if y + ROW_H <= list_r.y + 2 or y >= list_r.bottom - 2:
                continue
            out.append((i, pygame.Rect(list_r.x + 2, y, list_r.w - 4, ROW_H)))
        return out

    def _shot_btns(self, rect):
        _l, _f, strip, _v, _b = self._shot_layout(rect)
        return {
            "next": pygame.Rect(strip.right - 92, strip.y + 1, 88, 20),
            "prev": pygame.Rect(strip.right - 186, strip.y + 1, 88, 20),
        }

    def _shot_step(self, d):
        if not self.shots:
            return
        self.shot_index = (self.shot_index + d) % len(self.shots)
        self.shot_bar.pos = 0.0
        self.sfx("tick")

    def _ensure_img(self, rect):
        """Carga y escala la captura actual al ancho del visor (con cache)."""
        _l, _f, _s, view, _b = self._shot_layout(rect)
        if not self.shots:
            self._img = None
            self._img_key = None
            return
        s = self.shots[self.shot_index]
        key = (s["path"], view.w)
        if self._img_key == key:
            return
        try:
            raw = pygame.image.load(s["path"])
            # convert() necesita display real (falla en headless): fallback
            # en cadena para no perder la imagen en ningun modo.
            try:
                raw = raw.convert_alpha()
            except Exception:
                try:
                    raw = raw.convert()
                except Exception:
                    pass
            h = max(1, round(raw.get_height() * view.w / raw.get_width()))
            self._img = pygame.transform.smoothscale(raw, (view.w, h))
            self._img_key = key
            self.shot_bar.pos = 0.0
        except Exception:
            self._img = None
            self._img_key = None

    # ------------------------------------------------------------ eventos
    def handle_event(self, e, rect):
        # pestañas
        if self.shots:
            tabs = self._tab_rects(rect)
            if e.type == pygame.MOUSEMOTION:
                self._hover = None
                for key, _label, r in tabs:
                    if r.inflate(2, 2).collidepoint(e.pos):
                        self._hover = ("tab", key)
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                for key, _label, r in tabs:
                    if r.collidepoint(e.pos):
                        if self.tab != key:
                            self.tab = key
                            self.sfx("click")
                        return True
        if self.tab == "shots":
            return self._handle_shots(e, rect)
        return self._handle_recuerdos(e, rect)

    def _handle_recuerdos(self, e, rect):
        top = self._top()
        sb_rect = pygame.Rect(rect.right - 18, rect.y + top, 16,
                              rect.h - top - 4)
        if e.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEMOTION,
                      pygame.MOUSEBUTTONUP, pygame.MOUSEWHEEL):
            if sb_rect.collidepoint(getattr(e, "pos", (0, 0))) or \
                    getattr(self.scroll_bar, "_drag", False):
                _, total = self._layout(rect.w - 20)
                self.scroll_bar.set_metrics(total, rect.h - top - 10)
                if self.scroll_bar.handle_event(e, sb_rect):
                    return True
        if e.type == pygame.MOUSEWHEEL:
            _, total = self._layout(rect.w - 20)
            self.scroll_bar.set_metrics(total, rect.h - top - 10)
            self.scroll_bar.handle_event(e, sb_rect)
            return True
        return False

    def _handle_shots(self, e, rect):
        list_r, _frame, _strip, view, sbar = self._shot_layout(rect)
        self._ensure_img(rect)
        img_h = self._img.get_height() if self._img is not None else 0
        # arrastre de la scrollbar del visor
        if e.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEMOTION,
                      pygame.MOUSEBUTTONUP):
            if (sbar.collidepoint(getattr(e, "pos", (0, 0))) or
                    getattr(self.shot_bar, "_drag", False)):
                self.shot_bar.set_metrics(img_h, view.h)
                if self.shot_bar.handle_event(e, sbar):
                    return True
        if e.type == pygame.MOUSEWHEEL:
            if list_r.collidepoint(e.pos):
                n = len(self.shots)
                visible = max(1, list_r.h // ROW_H)
                self.list_off = max(0, min(self.list_off - e.y * 2,
                                           max(0, n - visible)))
                self.sfx("tick")
                return True
            self.shot_bar.set_metrics(img_h, view.h)
            self.shot_bar.handle_event(e, sbar)
            return True
        if e.type == pygame.MOUSEMOTION:
            self._hover = None
            for i, r in self._list_rows(rect):
                if r.collidepoint(e.pos):
                    self._hover = ("row", i)
            for k, r in self._shot_btns(rect).items():
                if r.collidepoint(e.pos):
                    self._hover = ("btn", k)
            return False
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for k, r in self._shot_btns(rect).items():
                if r.collidepoint(e.pos):
                    self._shot_step(1 if k == "next" else -1)
                    return True
            for i, r in self._list_rows(rect):
                if r.collidepoint(e.pos):
                    if self.shot_index != i:
                        self.shot_index = i
                        self.shot_bar.pos = 0.0
                        self.sfx("tick")
                    return True
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_RIGHT:
                self._shot_step(1)
                return True
            if e.key == pygame.K_LEFT:
                self._shot_step(-1)
                return True
        return False

    # ------------------------------------------------------------ dibujo
    def _draw_reaction(self, surf, r, mine):
        """Badge de reaccion estilo WhatsApp: pastilla blanca + corazon."""
        spr = emoji_sprite("emoji_heart.png", 11)
        bw = spr.get_width() + 8
        bh = 15
        # pegado a la esquina inferior interna (como el chat real):
        # burbujas de el -> abajo-izquierda; de ella -> abajo-derecha
        bx = r.x + 2 if mine else r.right - bw - 2
        by = r.bottom - bh + 4
        pill = pygame.Rect(bx, by, bw, bh)
        pygame.draw.rect(surf, (255, 255, 255), pill)
        pygame.draw.rect(surf, (188, 132, 156), pill, 1)
        surf.blit(spr, (pill.x + 4, pill.y + (bh - spr.get_height()) // 2))

    def _header(self, surf, rect):
        head = pygame.Rect(rect.x, rect.y, rect.w, 62)
        # banner plano de epoca (sin gradiente) con luz de 1px
        pygame.draw.rect(surf, (226, 44, 114), head)
        pygame.draw.line(surf, (255, 156, 200), (head.x, head.y),
                         (head.right - 1, head.y))
        pygame.draw.line(surf, (150, 20, 70), (head.x, head.bottom - 1),
                         (head.right - 1, head.bottom - 1))
        av = pygame.Rect(rect.x + 14, rect.y + 11, 40, 40)
        pygame.draw.rect(surf, (255, 255, 255), av)
        pygame.draw.rect(surf, (140, 24, 66), av, 1)
        heart = self.images.get("heart")
        if heart is not None:
            surf.blit(pygame.transform.scale(heart, (30, 30)),
                      (av.centerx - 15, av.centery - 15))
        f_name = self.fonts[("ui_b", 19)]
        surf.blit(f_name.render("Mia", True, (255, 255, 255)),
                  (rect.x + 66, rect.y + 11))
        f_sub = self.fonts[("ui", 13)]
        # punto de estado verde "en linea"
        pygame.draw.rect(surf, (120, 220, 130), (rect.x + 68, rect.y + 38, 8, 8))
        sub = "en linea · recuerdos guardados"
        if self.shots and self.tab == "shots":
            sub = f"en linea · {len(self.shots)} capturas reales"
        surf.blit(f_sub.render(sub, True, (255, 224, 236)),
                  (rect.x + 82, rect.y + 35))
        pixel_heart = self.images.get("heart_taskbar")
        f_cnt = self.fonts[("ui_b", 13)]
        cnt = f"{len(self.messages)}" if not (self.shots and
                                              self.tab == "shots") \
            else f"{len(self.shots)}"
        cw = f_cnt.size(cnt)[0]
        surf.blit(f_cnt.render(cnt, True, (255, 255, 255)),
                  (rect.right - 34 - cw, rect.y + 24))
        if pixel_heart is not None:
            surf.blit(pixel_heart, (rect.right - 28, rect.y + 20))

    def _draw_tabs(self, surf, rect):
        """Tira de pestañas estilo Win98 bajo el header."""
        ch = C.CHROME
        strip = pygame.Rect(rect.x, rect.y + HEAD_H, rect.w, TAB_H)
        pygame.draw.rect(surf, mix(ch["FACE"], ch["LT"], 0.5), strip)
        pygame.draw.line(surf, ch["SH"], (strip.x, strip.bottom - 1),
                         (strip.right - 1, strip.bottom - 1))
        for key, label, r in self._tab_rects(rect):
            active = self.tab == key
            r2 = pygame.Rect(r.x, r.y - (2 if active else 0), r.w,
                             r.h + (2 if active else 0))
            face = ch["FACE"] if active else mix(ch["FACE"], ch["LT"], 0.45)
            hov = self._hover == ("tab", key) and not active
            if hov:
                face = ch["LT"]
            pygame.draw.rect(surf, face, r2)
            # luz arriba/izquierda, sombra derecha (bisel de pestaña)
            pygame.draw.line(surf, ch["HL"], (r2.x, r2.y), (r2.right - 1, r2.y))
            pygame.draw.line(surf, ch["HL"], (r2.x, r2.y), (r2.x, r2.bottom - 1))
            pygame.draw.line(surf, ch["SH"], (r2.right - 1, r2.y),
                             (r2.right - 1, r2.bottom - 2))
            if not active:
                pygame.draw.line(surf, ch["SH"], (r2.x, r2.bottom - 1),
                                 (r2.right - 1, r2.bottom - 1))
            f = self.fonts[("ui_b" if active else "ui", 13)]
            t = f.render(label, True,
                         C.TEXT_DARK if active else C.TEXT_MID)
            surf.blit(t, (r2.centerx - t.get_width() // 2,
                          r2.centery - t.get_height() // 2))

    # -- vista recuerdos (igual que siempre, pero bajo las pestañas)
    def _draw_recuerdos(self, surf, fonts, rect):
        top = self._top()
        view_w = rect.w - 20
        items, total = self._layout(view_w)
        self.scroll_bar.set_metrics(total, rect.h - top - 10)
        self.scroll_bar.clamp()
        scroll = self.scroll_bar.pos

        f_txt = fonts[F_TXT]
        f_date = fonts[F_DATE]
        f_note = fonts[F_NOTE]
        f_small = fonts[F_SMALL]

        clip = surf.get_clip()
        body_top = rect.y + top
        surf.set_clip(pygame.Rect(rect.x, body_top, rect.w, rect.h - top))

        for it in items:
            r = self._item_rect(it, view_w)
            r.x += rect.x
            r.y = body_top + it["y"] - scroll
            if r.bottom < body_top - 40 or r.top > rect.bottom + 40:
                continue

            if it["kind"] == "date":
                chip = pygame.Rect(r.x, r.y, r.w, 17)
                pygame.draw.rect(surf, C.CHROME["LT"], chip)
                bevel(surf, chip, "thin_in")
                t = f_date.render(it["text"], True, (150, 96, 120))
                surf.blit(t, t.get_rect(center=chip.center))
                continue

            if it["kind"] == "msg":
                mine = it["mine"]
                fill = (255, 158, 198) if mine else (255, 255, 255)
                edge = (198, 42, 106) if mine else (214, 158, 180)
                pygame.draw.rect(surf, fill, r)
                pygame.draw.rect(surf, edge, r, 1)
                ty = r.y + 6
                for ln in it["lines"]:
                    surf.blit(f_txt.render(ln, True,
                                           (60, 12, 30) if mine else (74, 20, 40)),
                              (r.x + 13, ty))
                    ty += 22
                if it["m"].get("reaction"):
                    self._draw_reaction(surf, r, mine)
                continue

            if it["kind"] == "memory":
                flash_now = self.flash and self.flash[0] == it["m"]["id"]
                # doble borde: hundido exterior + blanco interior
                pygame.draw.rect(surf, C.CHROME["LT"], r.inflate(4, 4))
                bevel(surf, r.inflate(4, 4), "thin_in")
                pygame.draw.rect(surf, (255, 255, 255), r)
                edge = (222, 42, 110) if flash_now else (255, 190, 212)
                pygame.draw.rect(surf, edge, r, 1)
                if flash_now:
                    pulse = int(120 + 100 * abs((self.flash[1] * 3) % 1 - 0.5))
                    pygame.draw.rect(surf, (222, 42, 110, pulse),
                                     r.inflate(8, 8), 2)
                fq = fonts[("serif_b", 40)]
                surf.blit(fq.render("\u201c", True, (255, 140, 180)),
                          (r.x + 16, r.y + 2))
                ty = r.y + 48
                for ln in it["lines"]:
                    t = f_txt.render(ln, True, (60, 24, 38))
                    surf.blit(t, t.get_rect(midtop=(r.centerx, ty)))
                    ty += 22
                hp = self.images.get("heart_taskbar")
                if hp is not None:
                    surf.blit(hp, (r.x + 22, r.bottom - 27))
                else:
                    draw_heart(surf, r.x + 26, r.bottom - 24, 13, (240, 90, 150))
                surf.blit(f_small.render("recuerdo guardado", True,
                                         (176, 116, 136)), (r.x + 42, r.bottom - 27))
                dt_ = f_small.render(it["m"]["date"], True, (190, 150, 164))
                surf.blit(dt_, (r.right - dt_.get_width() - 16, r.bottom - 27))
                continue

            if it["kind"] == "note":
                paper_shadow(surf, r, dist=2, alpha=60)
                pygame.draw.rect(surf, (255, 240, 176), r)
                pygame.draw.rect(surf, (206, 178, 98), r, 1)
                tape = pygame.Rect(r.centerx - 24, r.y - 5, 48, 11)
                pygame.draw.rect(surf, (232, 232, 232), tape)
                pygame.draw.rect(surf, (196, 196, 196), tape, 1)
                surf.blit(f_small.render("nota", True, (170, 132, 40)),
                          (r.x + 13, r.y + 4))
                ty = r.y + 20
                for ln in it["lines"]:
                    surf.blit(f_note.render(ln, True, (96, 70, 24)), (r.x + 14, ty))
                    ty += 18
                continue

        surf.set_clip(clip)

        # scrollbar clasica
        sb_rect = pygame.Rect(rect.right - 18, rect.y + top, 16,
                              rect.h - top - 4)
        self.scroll_bar.draw(surf, sb_rect)
        self.status = [f"{len(self.messages)} mensajes guardados",
                       "en linea desde 12.06.2026"]

    # -- vista capturas reales
    def _draw_shots(self, surf, fonts, rect):
        list_r, frame, strip, view, sbar = self._shot_layout(rect)
        ch = C.CHROME

        # lista de fechas (contactos)
        pygame.draw.rect(surf, (255, 255, 255), list_r)
        bevel(surf, list_r, "in", 2)
        f_date = fonts[("ui_b", 13)]
        f_cap = fonts[("ui", 12)]
        clip = surf.get_clip()
        surf.set_clip(list_r.inflate(-4, -4))
        for i, r in self._list_rows(rect):
            s = self.shots[i]
            sel = i == self.shot_index
            hov = self._hover == ("row", i)
            if sel:
                pygame.draw.rect(surf, C.SEL_BG, r)
            elif hov:
                pygame.draw.rect(surf, (255, 228, 238), r)
            elif i % 2 == 0:
                pygame.draw.rect(surf, (255, 250, 252), r)
            t1 = f_date.render(fecha_es(s["date"]),
                               True, C.SEL_TEXT if sel else (96, 40, 60))
            surf.blit(t1, (r.x + 8, r.y + 4))
            if s["caption"]:
                t2 = f_cap.render(trunc(f_cap, s["caption"], r.w - 18), True,
                                  (255, 255, 255) if sel else (172, 122, 142))
                surf.blit(t2, (r.x + 8, r.y + 19))
        surf.set_clip(clip)

        # visor
        pygame.draw.rect(surf, (252, 246, 249), frame)
        bevel(surf, frame, "in", 2)
        self._ensure_img(rect)
        if self._img is not None:
            self.shot_bar.set_metrics(self._img.get_height(), view.h)
            self.shot_bar.clamp()
            clip2 = surf.get_clip()
            surf.set_clip(view)
            x = view.x + (view.w - self._img.get_width()) // 2
            surf.blit(self._img, (x, view.y - self.shot_bar.pos))
            surf.set_clip(clip2)
            self.shot_bar.draw(surf, sbar)

        # tira inferior: fecha + caption + botones
        pygame.draw.rect(surf, ch["FACE"], strip)
        pygame.draw.line(surf, ch["SH"], (strip.x, strip.y),
                         (strip.right - 1, strip.y))
        pygame.draw.line(surf, ch["HL"], (strip.x, strip.bottom - 1),
                         (strip.right - 1, strip.bottom - 1))
        s = self.shots[self.shot_index]
        f_st = fonts[("ui", 13)]
        txt = fecha_es(s["date"])
        if s["caption"]:
            txt += f"  ·  {s['caption']}"
        surf.blit(f_st.render(trunc(f_st, txt, strip.w - 214), True, C.TEXT_DARK),
                  (strip.x + 8, strip.y + 4))
        cnt = f"{self.shot_index + 1} / {len(self.shots)}"
        t_cnt = fonts[("ui", 12)].render(cnt, True, C.TEXT_MID)
        surf.blit(t_cnt, (strip.right - 196, strip.y + 5))
        for k, r in self._shot_btns(rect).items():
            push_button(surf, r, "&Anterior" if k == "prev" else "Siguie&nte",
                        fonts,
                        state="pressed" if self._hover == ("btn", k)
                        else "normal",
                        kind="ui", size=13)
        self.status = [f"captura {self.shot_index + 1} de {len(self.shots)}",
                       "las conversaciones de verdad"]

    def draw(self, surf, fonts, rect, focused):
        _ = focused
        # fondo blanco rosado con puntos sutiles
        pygame.draw.rect(surf, (255, 250, 252), rect)
        dots = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        for yy in range(0, rect.h, 22):
            for xx in range(0, rect.w, 22):
                pygame.draw.circle(dots, (240, 198, 214, 30), (xx + 6, yy + 6), 1)
        surf.blit(dots, rect.topleft)
        self._header(surf, rect)
        if self.shots:
            self._draw_tabs(surf, rect)
        if self.tab == "shots" and self.shots:
            self._draw_shots(surf, fonts, rect)
        else:
            self._draw_recuerdos(surf, fonts, rect)

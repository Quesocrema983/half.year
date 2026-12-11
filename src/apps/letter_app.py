"""Love.letter.doc — WordPad de epoca con la carta y frases clickeables."""
import math

import pygame

from src import config as C
from src.content import load_letter
from src.engine.gui import (AppBody, VScroll, bevel, dotted_line, draw_heart,
                            paper_shadow, trunc, wrap_text)

LINK = (196, 52, 96)
LINK_HOVER = (255, 214, 230)


class LetterBody(AppBody):
    def __init__(self, app):
        super().__init__(app)
        doc = load_letter()
        self.title = doc["title"]
        self.segments = doc["segments"]
        self.scroll_bar = VScroll()
        self.doc_h = 0
        self.cache = None
        self.cache_w = None
        self.cache_zoom = None
        self.hover_link = None
        self._arrow = True
        self.zoom = 1.0
        self.font_size = 15
        self._hover_tb = None
        self._tb_rects = {}
        self.menus = [
            ("&Archivo", [
                ("&Nuevo", "new"),
                ("&Imprimir...", "print"),
                None,
                ("&Salir", "__close__"),
            ]),
            ("&Edicion", [("&Seleccionar todo", "selall")]),
            ("&Formato", [
                ("Letra mas &grande", "zoom_in"),
                ("Letra mas &pequena", "zoom_out"),
                None,
                ("&Fuente rosa", "pink", {"checked": False}),
            ]),
            ("&Ver", [("&Recargar", "reload")]),
            ("A&yuda", [
                ("&Acerca de Love.letter...", "about"),
                ("&Consejos del autor", "tips"),
            ]),
        ]
        self.status = ["pagina 1 de 1"]

    # ------------------------------------------------------------ menu
    def wm(self):
        return self.app.scenes.get("desktop").wm

    def on_menu(self, action):
        if action == "print":
            self.wm().message_box(
                self.app, "Imprimir",
                ["la impresora esta ocupada:",
                 "lleva 6 meses imprimiendo esto en el corazon."],
                icon="warn", buttons=(("&Aceptar", "ok"),))
        elif action == "new":
            self.wm().message_box(
                self.app, "Nuevo documento",
                ["no se puede crear un documento nuevo.",
                 "este ya es el mejor que has leido."],
                icon="error", buttons=(("&Aceptar", "ok"),))
        elif action == "selall":
            self.sfx("ding")
            self.app.toasts.show("Love.letter",
                                 "seleccionado: todo, con el corazon",
                                 icon="heart")
        elif action == "zoom_in":
            self.font_size = min(19, self.font_size + 2)
            self.cache = None
            self.sfx("click")
        elif action == "zoom_out":
            self.font_size = max(11, self.font_size - 2)
            self.cache = None
            self.sfx("click")
        elif action == "reload":
            self.cache = None
            self.sfx("notify")
        elif action == "about":
            self.wm().message_box(
                self.app, "Acerca de Love.letter",
                ["Love.letter  ·  WordPad de HALF.YEAR",
                 "",
                 "documento: carta de 6 meses",
                 "formato: amor puro, sin comprimir",
                 "las frases rosadas esconden recuerdos."],
                icon="letter", buttons=(("&Aceptar", "ok"),))
        elif action == "tips":
            self.wm().message_box(
                self.app, "Consejos del autor",
                ["1. lee despacio, no hay prisa.",
                 "2. toca las frases rosadas.",
                 "3. si llegas al final, es porque eres Mia."],
                icon="info", buttons=(("&Aceptar", "ok"),))

    # ------------------------------------------------------------ layout
    def _page_rect(self, rect):
        return pygame.Rect(rect.x + 26, rect.y + 74, rect.w - 58, rect.h - 92)

    def _layout(self, w):
        if (self.cache is not None and self.cache_w == w
                and self.cache_zoom == self.font_size):
            return self.cache
        f = self.fonts[("serif", self.font_size)]
        space = f.size(" ")[0]
        max_w = w - 48
        words = []
        y = 76
        for text, link in self.segments:
            for raw in text.split("\n"):
                if not raw.strip():
                    y += 10
                    continue
                x = 0
                for word in raw.split(" "):
                    if not word:
                        continue
                    ww = f.size(word)[0]
                    if x + ww > max_w and x > 0:
                        x, y = 0, y + 24
                    words.append(dict(x=x, y=y, text=word, link=link, w=ww))
                    x += ww + space
                y += 24
        self.doc_h = y + 20
        self.cache = words
        self.cache_w = w
        self.cache_zoom = self.font_size
        return words

    # ------------------------------------------------------------ eventos
    def handle_event(self, e, rect):
        page = self._page_rect(rect)
        sb_rect = pygame.Rect(rect.right - 18, rect.y, 16, rect.h - 2)
        if e.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEMOTION,
                      pygame.MOUSEBUTTONUP, pygame.MOUSEWHEEL):
            if sb_rect.collidepoint(getattr(e, "pos", (0, 0))) or \
                    getattr(self.scroll_bar, "_drag", False):
                self.scroll_bar.set_metrics(self.doc_h, page.h)
                if self.scroll_bar.handle_event(e, sb_rect):
                    return True
        if e.type == pygame.MOUSEWHEEL:
            self.scroll_bar.set_metrics(self.doc_h, page.h)
            self.scroll_bar.handle_event(e, sb_rect)
            return True
        if e.type == pygame.KEYDOWN:
            step = 60 if e.key == pygame.K_DOWN else \
                -60 if e.key == pygame.K_UP else \
                page.h if e.key == pygame.K_PAGEDOWN else \
                -page.h if e.key == pygame.K_PAGEUP else 0
            if step:
                self.scroll_bar.pos += step
                self.scroll_bar.clamp()
                return True
        if e.type == pygame.MOUSEMOTION:
            self._update_hover(e.pos, rect, page)
            self._hover_tb = None
            names = {"new": "Nuevo (no hace falta)",
                     "open": "Abrir (ya esta abierto)",
                     "save": "Guardar (imposible perder esto)",
                     "print": "Imprimir",
                     "B": "Negrita", "I": "Cursiva", "U": "Subrayado",
                     "left": "Alinear a la izquierda",
                     "center": "Centrar",
                     "heart": "Insertar corazon"}
            for key, r in self._tb_rects.items():
                if r.collidepoint(e.pos):
                    self._hover_tb = key
                    self.app.tooltips.request(names.get(key, key), r)
            return False
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self._hover_tb:
                self._toolbar_click(self._hover_tb)
                return True
            words = self._layout(page.w)
            x = e.pos[0] - page.x - 24
            y = e.pos[1] - page.y + self.scroll_bar.pos
            for wd in words:
                if wd["link"] and pygame.Rect(wd["x"], wd["y"], wd["w"],
                                              21).collidepoint((x, y)):
                    desk = self.app.scenes.get("desktop")
                    if desk is not None:
                        desk.open_app("messages",
                                      payload={"message_id": wd["link"]})
                    return True
        return False

    def _update_hover(self, pos, rect, page):
        words = self._layout(page.w)
        x = pos[0] - page.x - 24
        y = pos[1] - page.y + self.scroll_bar.pos
        self.hover_link = None
        for wd in words:
            if wd["link"] and pygame.Rect(wd["x"], wd["y"], wd["w"],
                                          21).collidepoint((x, y)):
                self.hover_link = wd
                break
        want_hand = self.hover_link is not None
        if want_hand != self._arrow:
            try:
                pygame.mouse.set_system_cursor(
                    pygame.SYSTEM_CURSOR_HAND if want_hand
                    else pygame.SYSTEM_CURSOR_ARROW)
            except Exception:
                pass
            self._arrow = not want_hand

    def _toolbar_click(self, key):
        self.sfx("click")
        if key == "print":
            self.on_menu("print")
        elif key == "heart":
            self.sfx("heart")
            self.app.toasts.show("Love.letter",
                                 "insertado un corazon invisible en el texto",
                                 icon="heart")
        else:
            self.app.toasts.show("Love.letter",
                                 "esta funcion esta desactivada por amor",
                                 icon="info")

    # ------------------------------------------------------------ toolbar
    TOOLBAR = ["new", "open", "save", "print", "|", "B", "I", "U", "|",
               "left", "center", "|", "heart"]

    def _draw_toolbar(self, surf, fonts, rect):
        tb = pygame.Rect(rect.x, rect.y, rect.w, 32)
        pygame.draw.rect(surf, C.CHROME["FACE"], tb)
        pygame.draw.line(surf, C.CHROME["SH"], (tb.x, tb.bottom - 1),
                         (tb.right, tb.bottom - 1))
        pygame.draw.line(surf, C.CHROME["HL"], (tb.x, tb.y), (tb.right, tb.y))
        self._tb_rects.clear()
        bx = rect.x + 8
        for glyph in self.TOOLBAR:
            if glyph == "|":
                sep = pygame.Rect(bx + 2, tb.y + 6, 2, tb.h - 12)
                bevel(surf, sep, "groove")
                bx += 10
                continue
            r = pygame.Rect(bx, tb.y + 4, 24, 24)
            self._tb_rects[glyph] = r
            if self._hover_tb == glyph:
                pygame.draw.rect(surf, C.CHROME["LT"], r)
                bevel(surf, r, "thin_out")
            self._tb_glyph(surf, fonts, r, glyph)
            bx += 27

    def _tb_glyph(self, surf, fonts, r, glyph):
        col = (96, 56, 66)
        if glyph == "new":
            pygame.draw.rect(surf, (255, 255, 255), (r.x + 6, r.y + 4, 11, 16))
            pygame.draw.rect(surf, col, (r.x + 6, r.y + 4, 11, 16), 1)
            pygame.draw.polygon(surf, (255, 255, 255),
                                [(r.x + 13, r.y + 4), (r.x + 17, r.y + 9),
                                 (r.x + 13, r.y + 9)])
            pygame.draw.line(surf, col, (r.x + 13, r.y + 4), (r.x + 17, r.y + 9))
        elif glyph == "open":
            pygame.draw.rect(surf, (255, 224, 160),
                             (r.x + 4, r.y + 7, 16, 12))
            pygame.draw.rect(surf, (214, 168, 92), (r.x + 4, r.y + 7, 16, 12), 1)
            pygame.draw.rect(surf, (255, 240, 200), (r.x + 7, r.y + 5, 10, 4))
        elif glyph == "save":
            pygame.draw.rect(surf, (120, 148, 210), (r.x + 5, r.y + 4, 14, 16))
            pygame.draw.rect(surf, (255, 255, 255), (r.x + 8, r.y + 5, 8, 6))
            pygame.draw.rect(surf, (70, 92, 150), (r.x + 9, r.y + 12, 6, 7))
        elif glyph == "print":
            pygame.draw.rect(surf, col, (r.x + 4, r.y + 10, 16, 9))
            pygame.draw.rect(surf, (255, 255, 255), (r.x + 7, r.y + 4, 10, 7))
            pygame.draw.rect(surf, (255, 255, 255), (r.x + 7, r.y + 15, 10, 5))
        elif glyph in ("B", "I", "U"):
            f = fonts[("ui_b" if glyph == "B" else "ui", 15)]
            t = f.render(glyph, True, col)
            surf.blit(t, t.get_rect(center=r.center))
            if glyph == "U":
                pygame.draw.line(surf, col, (r.centerx - 5, r.centery + 8),
                                 (r.centerx + 5, r.centery + 8), 1)
        elif glyph == "left":
            for i in range(3):
                pygame.draw.line(surf, col, (r.x + 5, r.y + 8 + i * 4),
                                 (r.right - 7 - i * 4, r.y + 8 + i * 4), 1)
        elif glyph == "center":
            for i in range(3):
                pygame.draw.line(surf, col, (r.x + 7, r.y + 8 + i * 4),
                                 (r.right - 9, r.y + 8 + i * 4), 1)
        elif glyph == "heart":
            hp = self.images.get("heart_taskbar")
            if hp is not None:
                surf.blit(hp, (r.centerx - 8, r.centery - 7))

    # ------------------------------------------------------------ dibujo
    def draw(self, surf, fonts, rect, focused):
        _ = focused
        pygame.draw.rect(surf, C.CHROME["FACE"], rect)
        self._draw_toolbar(surf, fonts, rect)

        # regla
        ruler = pygame.Rect(rect.x, rect.y + 32, rect.w, 16)
        pygame.draw.rect(surf, (255, 255, 255), ruler)
        pygame.draw.line(surf, C.CHROME["SH"], (ruler.x, ruler.bottom - 1),
                         (ruler.right, ruler.bottom - 1))
        pygame.draw.line(surf, C.CHROME["HL"], (ruler.x, ruler.y),
                         (ruler.right, ruler.y))
        for i in range(0, rect.w - 16, 10):
            x = rect.x + 12 + i
            h = 5 if i % 50 else 9
            pygame.draw.line(surf, (176, 150, 160), (x, ruler.y + 2),
                             (x, ruler.y + 2 + h), 1)

        # pagina
        page = self._page_rect(rect)
        paper_shadow(surf, page, dist=3, alpha=70)
        pygame.draw.rect(surf, (255, 255, 255), page)
        pygame.draw.rect(surf, (188, 172, 178), page, 1)
        # marca de agua: corazon sutil al centro de la hoja
        wm = pygame.Surface((page.w, page.h), pygame.SRCALPHA)
        draw_heart(wm, page.w // 2, page.h // 2 + 34, 44, (244, 200, 214, 60))
        surf.blit(wm, page.topleft)

        words = self._layout(page.w)
        self.scroll_bar.set_metrics(self.doc_h, page.h)
        self.scroll_bar.clamp()
        clip = surf.get_clip()
        surf.set_clip(page)
        ox, oy = page.x + 24, page.y - self.scroll_bar.pos

        # titulo del documento
        f_title = fonts[("serif_b", 23)]
        t = f_title.render(self.title, True, (58, 38, 42))
        surf.blit(t, t.get_rect(midtop=(page.centerx, oy + 10)))
        pygame.draw.line(surf, (226, 196, 190),
                         (page.centerx - 70, oy + 42), (page.centerx + 70, oy + 42), 1)
        draw_heart(surf, page.centerx, oy + 54, 11, (226, 150, 170))

        f = fonts[("serif", self.font_size)]
        for wd in words:
            pos = (ox + wd["x"], oy + wd["y"])
            if pos[1] < page.y - 24 or pos[1] > page.bottom:
                continue
            if wd["link"]:
                r = pygame.Rect(pos[0] - 2, pos[1] - 1, wd["w"] + 4, 21)
                if self.hover_link is wd:
                    pygame.draw.rect(surf, LINK_HOVER, r)
                surf.blit(f.render(wd["text"], True, LINK), pos)
                dotted_line(surf, (222, 120, 155), (pos[0], pos[1] + 19),
                            (pos[0] + wd["w"], pos[1] + 19), 1, 2, 2)
            else:
                surf.blit(f.render(wd["text"], True, (56, 44, 42)), pos)
        surf.set_clip(clip)

        # scrollbar clasica
        sb_rect = pygame.Rect(rect.right - 18, rect.y, 16, rect.h - 2)
        self.scroll_bar.draw(surf, sb_rect)

        # estado
        pages = max(1, math.ceil(self.doc_h / max(1, page.h)))
        cur_page = int(self.scroll_bar.pos // max(1, page.h)) + 1
        n_words = sum(len(t.split()) for t, _ in self.segments)
        self.status = [f"pagina {cur_page} de {pages}",
                       f"{n_words} palabras",
                       f"zoom {int(self.zoom * (self.font_size / 15) * 100)}%"]

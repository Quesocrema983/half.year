"""Minecraft.exe — mini platformer de Temu con logro de 6 meses."""
import math
import random

import pygame

from src import config as C
from src.engine.gui import AppBody, bevel, pixel_heart, vgrad

TILE = 32
GRAVITY = 1650.0
MOVE = 250.0
JUMP = -575.0

PINK = (255, 118, 168)
PINK_DARK = (196, 52, 106)


def _hash(x, y):
    n = (x * 374761393 + y * 668265263) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return (n ^ (n >> 16)) & 0xFF


class Level:
    def __init__(self, name, width, platforms, items, obstacles, goal, spawn,
                 hearts=3, sky=((116, 184, 226), (196, 230, 246)), night=False):
        self.name = name
        self.width = width
        self.platforms = [pygame.Rect(x * TILE, y * TILE, w * TILE, h * TILE)
                          for x, y, w, h in platforms]
        self.items = [pygame.Rect(x * TILE + 8, y * TILE + 8, 16, 16)
                      for x, y in items]
        self.obstacles = []
        for kind, x, y, axis, lo, hi, speed in obstacles:
            self.obstacles.append(dict(kind=kind, x=x * TILE, y=y * TILE,
                                       axis=axis, lo=lo * TILE, hi=hi * TILE,
                                       speed=speed, t=random.random() * 6.28,
                                       rect=pygame.Rect(x * TILE, y * TILE,
                                                        30, 30)))
        self.goal = pygame.Rect(goal[0] * TILE, goal[1] * TILE,
                                goal[2] * TILE, goal[3] * TILE)
        self.spawn = (spawn[0] * TILE, spawn[1] * TILE)
        self.hearts = hearts
        self.sky = sky
        self.night = night


def make_levels():
    lv1 = Level(
        "NIVEL 1 · el loot perdido", 46,
        platforms=[(0, 12, 14, 2), (16, 12, 10, 2), (28, 12, 18, 2),
                   (5, 9, 4, 1), (11, 7, 3, 1), (18, 9, 4, 1),
                   (24, 7, 3, 1), (31, 9, 4, 1), (37, 7, 3, 1)],
        items=[(6, 8), (12, 6), (19, 8), (25, 6), (32, 8), (38, 6)],
        obstacles=[], goal=(42, 10, 2, 2), spawn=(2, 10),
    )
    lv2 = Level(
        "NIVEL 2 · obstaculos random", 48,
        platforms=[(0, 12, 20, 2), (22, 12, 8, 2), (32, 12, 16, 2),
                   (6, 9, 3, 1), (15, 8, 3, 1), (25, 7, 3, 1), (36, 8, 3, 1)],
        items=[],
        obstacles=[("scissors", 8, 10.6, "x", 6, 14, 1.4),
                   ("drink", 17, 8.6, "y", 6, 10.8, 1.1),
                   ("fridge", 24, 10.4, "x", 22, 30, 1.0),
                   ("scissors", 34, 10.6, "x", 33, 39, 1.8)],
        goal=(44, 10, 2, 2), spawn=(2, 10),
    )
    lv3 = Level(
        "NIVEL 3 · la casita del futuro", 36,
        platforms=[(0, 12, 36, 2), (10, 9, 4, 1), (18, 8, 3, 1)],
        items=[],
        obstacles=[],
        goal=(30, 9, 2, 3), spawn=(2, 10),
        sky=((64, 70, 130), (232, 150, 150)), night=True,
    )
    return [lv1, lv2, lv3]


class MinecraftBody(AppBody):
    def __init__(self, app):
        super().__init__(app)
        self.levels = make_levels()
        self.level_i = 0
        self.state = "start"       # start | play | pause | win
        self.win_t = 0.0
        self.banner = 0.0
        self.achieved = False
        self._char_cache = {}
        self.reset_level()
        self.state = "start"
        self.menus = [
            ("&Juego", [
                ("&Reiniciar nivel", "restart"),
                ("&Pausa", "pause"),
            ]),
            ("A&yuda", [
                ("&Controles...", "controls"),
                ("&Acerca de Minecraft de Temu...", "about"),
            ]),
        ]
        self.status = ["nivel -/3", "pulsa ENTER para empezar"]

    def wm(self):
        return self.app.scenes.get("desktop").wm

    def on_menu(self, action):
        if action == "restart":
            self.reset_level()
            self.sfx("click")
        elif action == "pause":
            if self.state == "play":
                self.state = "pause"
            elif self.state == "pause":
                self.state = "play"
        elif action == "controls":
            self.wm().message_box(
                self.app, "Controles",
                ["moverse:  flechas izquierda / derecha  (o A / D)",
                 "saltar:  ESPACIO, flecha arriba o W",
                 "pausa:  P",
                 "objetivo:  recoger el loot y llegar a la meta"],
                icon="info", buttons=(("&Aceptar", "ok"),))
        elif action == "about":
            self.wm().message_box(
                self.app, "Acerca de Minecraft de Temu",
                ["Minecraft de Temu  ·  version 6.0",
                 "",
                 "graficos: bloc de notas",
                 "motor fisico: fe y mariposas",
                 "servidores: solo para 2 jugadoras"],
                icon="minecraft", buttons=(("&Aceptar", "ok"),))

    # ------------------------------------------------------------ estado
    def reset_level(self):
        lv = self.levels[self.level_i]
        self.lv = lv
        self.items = [r.copy() for r in lv.items]
        self.collected = 0
        self.obstacles = []
        for o in lv.obstacles:
            d = dict(o)
            d["rect"] = o["rect"].copy()
            self.obstacles.append(d)
        self.hearts = lv.hearts
        self.player = pygame.Rect(lv.spawn[0], lv.spawn[1], 22, 28)
        self.vx = 0.0
        self.vy = 0.0
        self.on_ground = False
        self.face = 1
        self.inv = 0.0
        self.walk = 0.0
        self.camera = 0.0
        self.done = False
        self.state = "play"

    def next_level(self):
        self.level_i += 1
        if self.level_i >= len(self.levels):
            self.state = "win"
            self.win_t = 0.0
            self.sfx("achieve")
            if not self.achieved:
                self.achieved = True
                self.app.toasts.show(
                    "LOGRO DESBLOQUEADO",
                    "yupiiiiiiiiii conseguiste el logro de 6 meses!!!",
                    icon="heart", dur=6.0)
        else:
            self.sfx("levelup")
            self.reset_level()
            self.banner = 2.2

    # ------------------------------------------------------------ eventos
    def handle_event(self, e, rect):
        if e.type == pygame.KEYDOWN:
            if self.state == "start" and e.key in (pygame.K_RETURN,
                                                   pygame.K_SPACE):
                self.reset_level()
                return True
            if self.state == "win" and e.key == pygame.K_RETURN:
                self.level_i = 0
                self.reset_level()
                return True
            if e.key == pygame.K_p:
                if self.state == "play":
                    self.state = "pause"
                elif self.state == "pause":
                    self.state = "play"
                return True
            if self.state == "play" and e.key in (pygame.K_SPACE,
                                                  pygame.K_UP, pygame.K_w):
                if self._grounded():
                    self.vy = JUMP
                    self.on_ground = False
                    self.sfx("jump")
                return True
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.state == "start":
                self.reset_level()
                return True
            if self.state == "win":
                self.level_i = 0
                self.reset_level()
                return True
        return False

    # ------------------------------------------------------------ fisica
    def _collide(self, rect, platforms):
        for p in platforms:
            if rect.colliderect(p):
                return p
        return None

    def update(self, dt):
        if self.state == "pause":
            return
        if self.state != "play":
            if self.state == "win":
                self.win_t += dt
            return
        keys = pygame.key.get_pressed()
        left = keys[pygame.K_LEFT] or keys[pygame.K_a]
        right = keys[pygame.K_RIGHT] or keys[pygame.K_d]
        target = (MOVE if right else 0) - (MOVE if left else 0)
        self.vx += (target - self.vx) * min(1.0, dt * 14)
        if abs(self.vx) < 4:
            self.vx = 0
        if right:
            self.face = 1
        elif left:
            self.face = -1

        self.vy += GRAVITY * dt
        if self.vy > 900:
            self.vy = 900

        self.player.x += self.vx * dt
        hit = self._collide(self.player, self.lv.platforms)
        if hit:
            if self.vx > 0:
                self.player.right = hit.left
            elif self.vx < 0:
                self.player.left = hit.right
            self.vx = 0

        self.player.y += self.vy * dt
        self.on_ground = False
        hit = self._collide(self.player, self.lv.platforms)
        if hit:
            if self.vy > 0:
                self.player.bottom = hit.top
                self.on_ground = True
                self.vy = 0
            elif self.vy < 0:
                self.player.top = hit.bottom
                self.vy = 0
        if not self.on_ground and self.vy >= 0:
            probe = self.player.move(0, 2)
            if self._collide(probe, self.lv.platforms):
                self.on_ground = True

        if self.player.top > 480:
            self._hurt()

        for i, r in enumerate(self.items):
            if r.colliderect(self.player):
                self.items.pop(i)
                self.collected += 1
                self.sfx("pickup")
                break

        if self.inv > 0:
            self.inv -= dt
        for o in self.obstacles:
            o["t"] += dt * o["speed"]
            lo, hi = o["lo"], o["hi"]
            span = (hi - lo)
            val = lo + (math.sin(o["t"]) * 0.5 + 0.5) * span
            if o["axis"] == "x":
                o["rect"].x = val
            else:
                o["rect"].y = val
            if self.inv <= 0 and o["rect"].colliderect(self.player):
                self._hurt()
                break

        need = len(self.lv.items)
        if self.player.colliderect(self.lv.goal) and self.collected >= need:
            self.done = True
            self.next_level()

        self.walk += abs(self.vx) * dt * 0.12
        target_cam = self.player.centerx - 300
        self.camera += (max(0, min(target_cam, self.lv.width * TILE - 720))
                        - self.camera) * min(1, dt * 8)
        if self.banner > 0:
            self.banner -= dt
        self.status = [f"nivel {self.level_i + 1}/3",
                       f"loot {self.collected}/{len(self.lv.items)}",
                       "vidas: " + "♥" * self.hearts]

    def _grounded(self):
        if self.on_ground:
            return True
        probe = self.player.move(0, 2)
        return self._collide(probe, self.lv.platforms) is not None

    def _hurt(self):
        self.hearts -= 1
        self.sfx("hurt")
        if self.hearts <= 0:
            self.reset_level()
            return
        self.player.topleft = (self.lv.spawn[0], self.lv.spawn[1])
        self.vx = self.vy = 0
        self.inv = 1.2

    # ------------------------------------------------------------ dibujo
    def _draw_world(self, surf, rect):
        lv = self.lv
        sky = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        vgrad(sky, sky.get_rect(), lv.sky[0], lv.sky[1])
        surf.blit(sky, rect.topleft)

        if lv.night:
            pygame.draw.circle(surf, (250, 240, 210), (rect.right - 110,
                                                       rect.y + 70), 34)
            pygame.draw.circle(surf, lv.sky[0], (rect.right - 96, rect.y + 62), 32)
        else:
            pygame.draw.circle(surf, (255, 244, 190), (rect.right - 110,
                                                       rect.y + 70), 38)

        for i, (cx, cy, s) in enumerate([(120, 90, 1.0), (420, 60, 0.8),
                                         (760, 120, 1.2), (980, 80, 0.9)]):
            sx = rect.x + ((cx - self.camera * 0.25) % (rect.w + 240)) - 120
            col = (255, 255, 255, 200) if not lv.night else (220, 220, 240, 140)
            cloud = pygame.Surface((110 * s, 44 * s), pygame.SRCALPHA)
            pygame.draw.ellipse(cloud, col, cloud.get_rect())
            pygame.draw.ellipse(cloud, col, (18 * s, 12 * s, 70 * s, 30 * s))
            surf.blit(cloud, (sx, rect.y + cy))

        hill_col = (96, 150, 96) if not lv.night else (54, 60, 92)
        for layer, speed, col in (
                (0, 0.35, hill_col),
                (1, 0.6, (78, 128, 78) if not lv.night else (44, 48, 76))):
            pts = [(rect.x, rect.bottom)]
            for x in range(0, rect.w + 40, 40):
                hx = x + self.camera * speed * 0.15
                h = 70 + math.sin(hx * 0.006 + layer) * 26 + \
                    math.cos(hx * 0.013) * 12
                pts.append((rect.x + x, rect.bottom - h))
            pts.append((rect.right, rect.bottom))
            pygame.draw.polygon(surf, col, pts)

        cam = self.camera
        for p in lv.platforms:
            sx = p.x - cam + rect.x
            if sx > rect.right or sx + p.w < rect.x:
                continue
            r = pygame.Rect(sx, rect.y + p.y, p.w, p.h)
            pygame.draw.rect(surf, (126, 86, 58), r)
            # bloques individuales con juntas (look Minecraft)
            for tx in range(0, p.w, TILE):
                for ty in range(0, p.h, TILE):
                    h = _hash(p.x + tx, p.y + ty)
                    if h % 3 == 0:
                        pygame.draw.rect(surf, (118, 80, 54),
                                         (r.x + tx, r.y + ty, TILE, TILE))
                    pygame.draw.rect(surf, (98, 66, 44),
                                     (r.x + tx, r.y + ty, TILE, TILE), 1)
                    if ty == 0:
                        # capa de pasto solo en la fila superior
                        pygame.draw.rect(surf, (104, 176, 74),
                                         (r.x + tx, r.y + ty, TILE, 6))
                        pygame.draw.rect(surf, (86, 150, 60),
                                         (r.x + tx, r.y + ty + 5, TILE, 3))
                        if h % 4 == 0:
                            pygame.draw.rect(surf, (104, 176, 74),
                                             (r.x + tx + 5 + h % 16,
                                              r.y + ty + 6, 4, 3))
                    if h % 5 == 0:
                        pygame.draw.rect(surf, (116, 78, 52),
                                         (r.x + tx + 7, r.y + ty + 14, 7, 7))
                    if h % 7 == 0:
                        pygame.draw.rect(surf, (160, 118, 80),
                                         (r.x + tx + 19, r.y + ty + 20, 6, 6))

        goal = pygame.Rect(lv.goal.x - cam + rect.x, rect.y + lv.goal.y,
                           lv.goal.w, lv.goal.h)
        if self.level_i == 2:
            self._draw_house(surf, goal)
        else:
            ready = self.collected >= len(lv.items)
            self._draw_portal(surf, goal, ready)

        for it in self.items:
            r = pygame.Rect(it.x - cam + rect.x, rect.y + it.y, it.w, it.h)
            if r.right < rect.x or r.left > rect.right:
                continue
            bob = math.sin(pygame.time.get_ticks() * 0.004 + it.x) * 3
            cx, cy = r.centerx, r.centery + bob
            # gema estilo diamante de Minecraft (facetas)
            pygame.draw.polygon(surf, (128, 238, 240),
                                [(cx - 9, cy - 3), (cx - 4, cy - 8),
                                 (cx + 4, cy - 8), (cx + 9, cy - 3),
                                 (cx, cy + 8)])
            pygame.draw.polygon(surf, (200, 255, 255),
                                [(cx - 5, cy - 8), (cx + 5, cy - 8),
                                 (cx + 6, cy - 3), (cx - 6, cy - 3)])
            pygame.draw.line(surf, (255, 255, 255), (cx - 3, cy - 6),
                             (cx + 1, cy - 1), 1)
            pygame.draw.polygon(surf, (56, 168, 180),
                                [(cx - 9, cy - 3), (cx - 4, cy - 8),
                                 (cx + 4, cy - 8), (cx + 9, cy - 3),
                                 (cx, cy + 8)], 1)
            # brillo parpadeante
            if int(pygame.time.get_ticks() * 0.003 + it.x) % 3 == 0:
                pygame.draw.rect(surf, (255, 255, 255), (cx + 4, cy - 11, 2, 2))

        for o in self.obstacles:
            r = pygame.Rect(o["rect"].x - cam + rect.x, rect.y + o["rect"].y,
                            o["rect"].w, o["rect"].h)
            if r.right < rect.x or r.left > rect.right:
                continue
            self._draw_obstacle(surf, o["kind"], r)

        self._draw_player(surf, rect)

    def _draw_house(self, surf, goal):
        x, y = goal.x, goal.y
        w, h = goal.w + 40, goal.h + 46
        base = pygame.Rect(x - 20, y + 26, w, h - 26)
        pygame.draw.rect(surf, (196, 154, 110), base)
        pygame.draw.rect(surf, (150, 112, 76), base, 3)
        roof = pygame.Rect(base.x - 18, base.y - 46, base.w + 36, 50)
        pygame.draw.polygon(surf, (150, 82, 82),
                            [(roof.x, roof.bottom), (roof.centerx, roof.y),
                             (roof.right, roof.bottom)])
        pygame.draw.polygon(surf, (120, 60, 60),
                            [(roof.x, roof.bottom), (roof.centerx, roof.y),
                             (roof.right, roof.bottom)], 3)
        door = pygame.Rect(base.centerx - 18, base.bottom - 62, 36, 62)
        pygame.draw.rect(surf, (110, 74, 50), door)
        pygame.draw.circle(surf, (255, 220, 120), (door.right - 8, door.centery), 3)
        win = pygame.Rect(base.x + 22, base.y + 34, 34, 30)
        pygame.draw.rect(surf, (255, 238, 170), win)
        pygame.draw.rect(surf, (120, 80, 52), win, 3)
        pygame.draw.line(surf, (120, 80, 52), (win.centerx, win.y),
                         (win.centerx, win.bottom), 2)
        from src.engine.gui import draw_heart
        draw_heart(surf, base.centerx, base.y - 58, 20, (255, 140, 170))

    def _draw_obstacle(self, surf, kind, r):
        if kind == "scissors":
            pygame.draw.circle(surf, (220, 220, 228), (r.x + 8, r.y + 10), 7, 3)
            pygame.draw.circle(surf, (220, 220, 228), (r.x + 8, r.y + 24), 7, 3)
            pygame.draw.line(surf, (200, 200, 210), (r.x + 13, r.y + 12),
                             (r.x + 28, r.y + 22), 4)
            pygame.draw.line(surf, (200, 200, 210), (r.x + 13, r.y + 22),
                             (r.x + 28, r.y + 12), 4)
        elif kind == "drink":
            pygame.draw.polygon(surf, (240, 120, 150),
                                [(r.x + 6, r.y + 4), (r.x + 24, r.y + 4),
                                 (r.x + 21, r.y + 30), (r.x + 9, r.y + 30)])
            pygame.draw.line(surf, (255, 255, 255), (r.x + 15, r.y + 4),
                             (r.x + 18, r.y - 6), 3)
            pygame.draw.circle(surf, (255, 200, 210), (r.x + 15, r.y + 8), 2)
        else:
            pygame.draw.rect(surf, (238, 240, 244), r.inflate(-2, -2))
            pygame.draw.rect(surf, (180, 184, 190), r.inflate(-2, -2), 2)
            pygame.draw.line(surf, (150, 154, 160), (r.x + 4, r.y + 12),
                             (r.right - 4, r.y + 12), 2)
            pygame.draw.rect(surf, (150, 154, 160), (r.right - 12, r.y + 6, 4, 8))

    def _draw_portal(self, surf, goal, ready):
        """Meta estilo portal del Nether: marco de obsidiana animado."""
        pygame.draw.rect(surf, (30, 20, 40), goal)
        for ty in range(0, goal.h, 8):
            for tx in range(0, goal.w, 8):
                h = _hash(goal.x + tx, goal.y + ty)
                col = (44, 30, 58) if h % 4 == 0 else (
                    (22, 14, 30) if h % 4 == 1 else (30, 20, 40))
                pygame.draw.rect(surf, col, (goal.x + tx, goal.y + ty, 8, 8))
        inner = goal.inflate(-16, -16)
        t = pygame.time.get_ticks() * 0.001
        if ready:
            pygame.draw.rect(surf, (140, 44, 178), inner)
            for i in range(9):
                yy = inner.y + int((t * 26 + i * 9) % inner.h)
                col = (198, 92, 232) if i % 2 == 0 else (160, 60, 200)
                pygame.draw.rect(surf, col, (inner.x, yy, inner.w, 4))
            for i in range(4):      # chispas blancas
                h = _hash(i, int(t * 4))
                sx_ = inner.x + 3 + h * (inner.w - 6) // 255
                sy_ = inner.y + 2 + (h * 5 + int(t * 46)) % (inner.h - 4)
                pygame.draw.rect(surf, (255, 255, 255), (sx_, sy_, 2, 2))
            pygame.draw.rect(surf, (255, 120, 190), goal, 2)
            f = self.fonts[("ui_b", 12)]
            txt = f.render("meta lista!", True, (255, 255, 255))
            sh = f.render("meta lista!", True, (60, 20, 40))
            surf.blit(sh, (goal.centerx - txt.get_width() // 2 + 1,
                           goal.y - 20 + 1))
            surf.blit(txt, (goal.centerx - txt.get_width() // 2, goal.y - 20))
        else:
            pygame.draw.rect(surf, (58, 46, 74), inner)
            pygame.draw.rect(surf, (40, 32, 52), inner, 2)
            cx, cy = goal.centerx, goal.centery - 2
            pygame.draw.circle(surf, (150, 150, 162), (cx, cy - 7), 5, 2)
            pygame.draw.rect(surf, (150, 150, 162), (cx - 7, cy - 5, 14, 11))
            pygame.draw.circle(surf, (80, 62, 86), (cx - 2, cy), 2)
            f = self.fonts[("ui", 11)]
            txt = f.render("recoge el loot", True, (255, 210, 150))
            surf.blit(txt, (goal.centerx - txt.get_width() // 2, goal.y - 18))

    def _draw_player(self, surf, rect):
        p = self.player
        if self.inv > 0 and int(self.inv * 12) % 2 == 0:
            return
        moving = abs(self.vx) > 10
        frame = int(self.walk * 1.7) % 4
        spr = self._char_surf(self.face, frame, moving, not self.on_ground)
        sx = int(p.centerx - 13 - self.camera + rect.x)
        sy = int(rect.y + p.bottom - 34)
        # sombra suave bajo los pies
        sh = pygame.Surface((30, 8), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (10, 4, 10, 70), sh.get_rect())
        surf.blit(sh, (int(p.centerx - 15 - self.camera + rect.x),
                       rect.y + p.bottom - 4))
        surf.blit(spr, (sx, sy))

    def _char_surf(self, face, frame, moving, air):
        """Personaje estilo Minecraft (26x34, 4 frames de caminata)."""
        key = (face, frame if moving else 0, moving, air)
        hit = self._char_cache.get(key)
        if hit is not None:
            return hit
        s = pygame.Surface((26, 34), pygame.SRCALPHA)
        SKIN = (244, 198, 160)
        SKIN_D = (222, 172, 134)
        HAIR = (236, 96, 146)
        HAIR_D = (204, 68, 118)
        SHIRT = (255, 118, 168)
        SHIRT_D = (224, 86, 138)
        PANTS = (96, 76, 130)
        PANTS_D = (74, 58, 102)
        SHOE = (56, 44, 78)
        EYE_B = (44, 32, 50)
        swing = (0, 3, 0, -3)[frame] if (moving and not air) else 0
        # brazo trasero (detras del torso)
        if air:
            pygame.draw.rect(s, SHIRT_D, (2, 9, 5, 11))
        else:
            pygame.draw.rect(s, SHIRT_D, (2, 13 - swing, 5, 11))
        # piernas
        if air:                     # recogidas en el salto
            pygame.draw.rect(s, PANTS_D, (5, 24, 7, 8))
            pygame.draw.rect(s, SHOE, (5, 29, 7, 3))
            pygame.draw.rect(s, PANTS, (14, 26, 7, 7))
            pygame.draw.rect(s, SHOE, (14, 30, 7, 3))
        else:
            pygame.draw.rect(s, PANTS_D, (6 + swing, 24, 7, 9))
            pygame.draw.rect(s, SHOE, (6 + swing, 30, 7, 3))
            pygame.draw.rect(s, PANTS, (13 - swing, 24, 7, 9))
            pygame.draw.rect(s, SHOE, (13 - swing, 30, 7, 3))
        # torso
        pygame.draw.rect(s, SHIRT, (7, 14, 12, 10))
        pygame.draw.rect(s, SHIRT_D, (7, 14, 3, 10))     # sombra lateral
        pygame.draw.rect(s, SHIRT_D, (7, 21, 12, 3))     # cinturon
        # cabeza (mirando a la derecha; se voltea si face<0)
        pygame.draw.rect(s, SKIN, (6, 0, 14, 14))
        pygame.draw.rect(s, HAIR, (5, 0, 16, 5))         # tapa de pelo
        pygame.draw.rect(s, HAIR_D, (5, 4, 4, 13))       # melena atras
        pygame.draw.rect(s, HAIR, (16, 4, 5, 3))         # flequillo
        pygame.draw.rect(s, (255, 255, 255), (9, 6, 4, 4))
        pygame.draw.rect(s, (255, 255, 255), (15, 6, 4, 4))
        pygame.draw.rect(s, EYE_B, (11, 7, 2, 2))
        pygame.draw.rect(s, EYE_B, (17, 7, 2, 2))
        pygame.draw.rect(s, (255, 190, 205), (8, 10, 2, 2))   # rubor
        pygame.draw.rect(s, (255, 190, 205), (18, 10, 2, 2))
        pygame.draw.rect(s, EYE_B, (13, 11, 4, 1))       # boquita
        # brazo delantero
        if air:
            pygame.draw.rect(s, SKIN, (19, 9, 5, 11))
            pygame.draw.rect(s, SKIN_D, (19, 9, 5, 3))
        else:
            pygame.draw.rect(s, SKIN, (19, 13 + swing, 5, 11))
            pygame.draw.rect(s, SKIN_D, (19, 13 + swing, 5, 3))
        if face < 0:
            s = pygame.transform.flip(s, True, False)
        if len(self._char_cache) > 64:
            self._char_cache.clear()
        self._char_cache[key] = s
        return s

    def _hud(self, surf, fonts, rect):
        f = fonts[("ui_b", 14)]
        badge = pygame.Rect(rect.x + 8, rect.y + 8,
                            min(320, f.size(self.lv.name)[0] + 20), 22)
        pygame.draw.rect(surf, (24, 20, 22), badge)
        pygame.draw.rect(surf, (90, 70, 60), badge, 1)
        surf.blit(f.render(self.lv.name, True, (255, 255, 255)),
                  (badge.x + 10, badge.y + 4))
        for i in range(3):
            x = rect.right - 34 - i * 22
            if i < self.hearts:
                pixel_heart(surf, x, rect.y + 10, 3, (255, 92, 146))
            else:
                pixel_heart(surf, x, rect.y + 10, 3, (90, 60, 70))
        if self.lv.items:
            need = len(self.lv.items)
            fs = fonts[("ui", 13)]
            txt = f"loot {self.collected}/{need}"
            t = fs.render(txt, True, (255, 255, 255))
            sh = fs.render(txt, True, (30, 20, 30))
            surf.blit(sh, (rect.x + 15, rect.y + 35))
            surf.blit(t, (rect.x + 14, rect.y + 34))
        if self.banner > 0:
            a = min(1.0, self.banner)
            overlay = pygame.Surface((rect.w, 54), pygame.SRCALPHA)
            pygame.draw.rect(overlay, (20, 14, 18, int(170 * a)),
                             overlay.get_rect())
            surf.blit(overlay, (rect.x, rect.centery - 27))
            t = fonts[("ui_b", 22)].render("!nivel completado!", True,
                                           (255, 220, 120))
            t.set_alpha(int(255 * a))
            surf.blit(t, t.get_rect(center=(rect.centerx, rect.centery)))

    def draw(self, surf, fonts, rect, focused):
        _ = focused
        self._draw_world(surf, rect)
        self._hud(surf, fonts, rect)

        if self.state == "start":
            self._start_screen(surf, fonts, rect)
        elif self.state == "pause":
            ov = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
            pygame.draw.rect(ov, (12, 10, 16, 170), ov.get_rect())
            surf.blit(ov, rect.topleft)
            t = fonts[("ui_b", 30)].render("PAUSA", True, (255, 220, 120))
            surf.blit(t, t.get_rect(center=(rect.centerx, rect.centery - 10)))
            s = fonts[("ui", 14)].render("pulsa P para seguir", True,
                                         (255, 200, 220))
            surf.blit(s, s.get_rect(center=(rect.centerx, rect.centery + 26)))
        elif self.state == "win":
            self._win(surf, fonts, rect)

    def _start_screen(self, surf, fonts, rect):
        """Portada del juego: personaje grande + logo con sombra dura."""
        ov = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        pygame.draw.rect(ov, (12, 10, 16, 195), ov.get_rect())
        surf.blit(ov, rect.topleft)

        cx = rect.centerx
        # personaje gigante caminando en sitio sobre un bloque de pasto
        frame = int(pygame.time.get_ticks() * 0.004) % 4
        spr = self._char_surf(1, frame, True, False)
        big = pygame.transform.scale(spr, (26 * 3, 34 * 3))
        bx = cx - 168
        by = rect.centery - 42
        block = pygame.Rect(bx - 18, by + 34 * 3, 26 * 3 + 36, 24)
        pygame.draw.rect(surf, (126, 86, 58), block)
        for tx in range(0, block.w, 8):
            h = _hash(tx, 3)
            if h % 3 == 0:
                pygame.draw.rect(surf, (116, 78, 52),
                                 (block.x + tx, block.y + 8, 8, 8))
        pygame.draw.rect(surf, (104, 176, 74), (block.x, block.y, block.w, 7))
        pygame.draw.rect(surf, (86, 150, 60), (block.x, block.y + 6, block.w, 3))
        surf.blit(big, (bx, by))

        # logo estilo caja de juego retro
        ft = fonts[("ui_b", 40)]
        title = "MINECRAFT"
        t1 = ft.render(title, True, (255, 255, 255))
        t1s = ft.render(title, True, (44, 28, 20))
        tx_ = cx + 52 - t1.get_width() // 2
        ty_ = rect.centery - 108
        surf.blit(t1s, (tx_ + 3, ty_ + 3))
        surf.blit(t1, (tx_, ty_))
        fsub = fonts[("ui_b", 22)]
        sub = "DE TEMU"
        s1 = fsub.render(sub, True, (255, 120, 175))
        surf.blit(s1, (tx_ + t1.get_width() - s1.get_width(), ty_ + 52))
        fver = fonts[("ui", 12)]
        ver = "v6.0 · edicion 6 meses · 3 niveles · 1 logro"
        surf.blit(fver.render(ver, True, (210, 180, 190)),
                  (tx_ + t1.get_width() // 2 - fver.size(ver)[0] // 2,
                   ty_ + 84))

        f_h = fonts[("ui", 14)]
        h1 = "flechas / A D: moverse   ·   ESPACIO: saltar   ·   P: pausa"
        surf.blit(f_h.render(h1, True, (230, 200, 210)),
                  (cx - f_h.size(h1)[0] // 2, rect.bottom - 78))
        if int(pygame.time.get_ticks() * 0.002) % 2 == 0:
            f_p = fonts[("ui", 15)]
            p1 = "pulsa ENTER para empezar"
            surf.blit(f_p.render(p1, True, (255, 160, 190)),
                      (cx - f_p.size(p1)[0] // 2, rect.bottom - 50))

    def _win(self, surf, fonts, rect):
        ov = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        pygame.draw.rect(ov, (20, 12, 24, 200), ov.get_rect())
        surf.blit(ov, rect.topleft)
        ft = fonts[("ui_b", 26)]
        t = ft.render("yupiiiiiiiiii conseguiste", True, (255, 220, 120))
        surf.blit(t, t.get_rect(center=(rect.centerx, rect.centery - 60)))
        t2 = ft.render("el logro de 6 meses!!!", True, (255, 220, 120))
        surf.blit(t2, t2.get_rect(center=(rect.centerx, rect.centery - 24)))
        rnd = random.Random(6)
        for i in range(44):
            x = rect.x + rnd.randrange(rect.w)
            y = rect.y + (rnd.randrange(rect.h) +
                          self.win_t * rnd.uniform(20, 70)) % rect.h
            pixel_heart(surf, x, y, rnd.choice((2, 3)),
                        rnd.choice([(255, 120, 168), (255, 220, 120),
                                    (150, 230, 180)]))
        fs = fonts[("ui", 15)]
        s = fs.render("te amo, Mia. gracias por jugar conmigo.", True,
                      (255, 255, 255))
        surf.blit(s, s.get_rect(center=(rect.centerx, rect.centery + 24)))
        if int(pygame.time.get_ticks() * 0.002) % 2 == 0:
            p = fonts[("ui", 13)].render("ENTER para volver a jugar", True,
                                         (255, 200, 220))
            surf.blit(p, p.get_rect(center=(rect.centerx, rect.bottom - 22)))

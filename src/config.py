"""HALF.YEAR — configuracion global del sistema.

Estetica: "Chicago Pink" — Windows 98 autentico (biseles, esquinas rectas,
tipografia pixel) con paleta rosa. Los colores de cromo (CHROME) son la base
de ventanas, taskbar y menus; cada app conserva un acento propio (THEMES).
"""
import os
import sys

# Base del bundle: raiz del proyecto desde el codigo fuente o, en el exe
# congelado (PyInstaller --onefile), la extraccion temporal interna.
_BUNDLE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if getattr(sys, "frozen", False):
    # Portable: logs, capturas y (si existe) content/ viven junto al exe.
    ROOT_DIR = os.path.dirname(sys.executable)
else:
    ROOT_DIR = _BUNDLE_ROOT

ASSET_DIR = os.path.join(_BUNDLE_ROOT, "assets")    # assets siempre del bundle
FONT_DIR = os.path.join(ASSET_DIR, "fonts")
IMG_DIR = os.path.join(ASSET_DIR, "img")
CONTENT_DIR = os.path.join(_BUNDLE_ROOT, "content")  # content empaquetado

# Carpeta content/ portable junto al exe (la musica y los archivos editables
# viven FUERA del exe a proposito). None si no existe o no esta congelado.
PORTABLE_CONTENT = (
    os.path.join(ROOT_DIR, "content")
    if getattr(sys, "frozen", False)
    and os.path.isdir(os.path.join(ROOT_DIR, "content"))
    else None
)


def content_path(*parts):
    """Ruta a un archivo de content/: primero el content/ portable junto al
    exe (si el archivo existe ahi), si no el content/ empaquetado en el exe."""
    if PORTABLE_CONTENT:
        p = os.path.join(PORTABLE_CONTENT, *parts)
        if os.path.exists(p):
            return p
    return os.path.join(CONTENT_DIR, *parts)

VW, VH = 1280, 720   # resolucion virtual interna (se escala al fullscreen)
FPS = 60

USER_NAME = "Mia"
APP_TITLE = "HALF.YEAR"
ANNIVERSARY = "12.12.2026"

# El minuto exacto donde todo empezo (6 meses antes: 12.06.2026 12:14)
MOMENT_YEAR, MOMENT_MONTH, MOMENT_DAY, MOMENT_HH, MOMENT_MM = \
    2026, 12, 12, 12, 14
MOMENT_DELAY = 2.5    # segundos tras llegar al escritorio antes de disparar

SAVER_IDLE = 45.0     # inactividad (s) antes del salvapantallas

# ------------------------------------------------------------------
# Paleta base
# ------------------------------------------------------------------
WHITE = (255, 255, 255)
BLACK = (16, 6, 12)

# Escritorio: rosa profundo con dither (el "teal" de Win98, pero nuestro)
DESKTOP_TOP = (222, 96, 142)
DESKTOP_BOTTOM = (176, 52, 104)

# ------------------------------------------------------------------
# CHROME — cromo Windows 98 rosa (biseles, ventanas, taskbar, menus)
#   HL     luz del bisel (arriba/izquierda)
#   LT     cara clara (campos hundidos, hover)
#   FACE   cara estandar del cromo
#   SH     sombra del bisel (abajo/derecha)
#   DK     sombra oscura (borde exterior)
#   FRAME  linea de marco casi negra
# ------------------------------------------------------------------
CHROME = dict(
    FACE=(240, 207, 221),
    LT=(248, 226, 237),
    HL=(255, 245, 249),
    SH=(178, 122, 148),
    DK=(114, 64, 90),
    FRAME=(74, 30, 50),
)

TITLE_A_TOP = (252, 122, 172)      # barra de titulo activa (gradiente)
TITLE_A_BOT = (218, 40, 108)
TITLE_I_TOP = (233, 198, 211)      # inactiva
TITLE_I_BOT = (205, 156, 175)
TITLE_TEXT_A = (255, 255, 255)
TITLE_TEXT_I = (255, 238, 246)

SEL_BG = (240, 92, 150)            # seleccion (texto/listas/menus)
SEL_TEXT = (255, 255, 255)

TEXT_DARK = (56, 20, 36)           # texto sobre cromo
TEXT_MID = (140, 84, 108)
TEXT_SOFT = (255, 236, 244)

TOOLTIP_BG = (255, 244, 176)
TOOLTIP_TEXT = (10, 10, 10)

TASKBAR_H = 40

START_SIDE_TOP = (252, 122, 172)   # franja lateral del menu inicio
START_SIDE_BOT = (198, 32, 100)

# ------------------------------------------------------------------
# Acentos por aplicacion (el cromo es comun; el cuerpo usa su acento)
# ------------------------------------------------------------------
THEMES = {
    "messages": dict(accent=(222, 42, 110), face=(255, 247, 250),
                     text=(74, 20, 40), muted=(158, 96, 116)),
    "love_letter": dict(accent=(178, 40, 84), face=(247, 243, 238),
                        text=(52, 36, 36), muted=(132, 108, 102)),
    "spotify": dict(accent=(30, 215, 96), face=(18, 18, 20),
                    text=(255, 255, 255), muted=(168, 168, 174)),
    "minecraft": dict(accent=(96, 170, 70), face=(24, 20, 26),
                      text=(255, 255, 255), muted=(200, 200, 210)),
    "calendar": dict(accent=(206, 62, 72), face=(252, 246, 236),
                     text=(58, 42, 36), muted=(150, 120, 105)),
    "calculator": dict(accent=(255, 84, 140), face=(62, 64, 70),
                       text=(245, 245, 240), muted=(178, 181, 187)),
    "things": dict(accent=(200, 96, 140), face=(186, 146, 96),
                   text=(72, 50, 28), muted=(124, 92, 58)),
    "important": dict(accent=(152, 58, 58), face=(236, 228, 210),
                      text=(58, 50, 38), muted=(132, 118, 94)),
}


def theme_for(app_id):
    return THEMES.get(app_id, THEMES["messages"])


def ch(key):
    """Acceso corto a un color del cromo."""
    return CHROME[key]

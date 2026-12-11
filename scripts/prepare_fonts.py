"""Copia las fuentes DejaVu desde matplotlib (en CI) a assets/fonts.

Si matplotlib no esta instalado, no hace nada: la app usa la fuente integrada.
"""
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DST = os.path.join(ROOT, "assets", "fonts")

FILES = ["DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "DejaVuSansMono.ttf",
         "DejaVuSerif.ttf", "DejaVuSerif-Bold.ttf"]

try:
    import matplotlib
except ImportError:
    print("matplotlib no instalado: se usara la fuente integrada de pygame")
    sys.exit(0)

src = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf")
os.makedirs(DST, exist_ok=True)
for name in FILES:
    s = os.path.join(src, name)
    d = os.path.join(DST, name)
    if os.path.exists(s):
        shutil.copy2(s, d)
        print("fuente:", name)
    else:
        print("no encontrada:", name)

"""Genera el .ico de HALF.YEAR a partir del corazon pixel-art."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src.assets import ensure_assets, icon_heart_big  # noqa: E402
from src import config as C  # noqa: E402

ensure_assets()

# usa el corazon grande (pixel) escalado con LANCZOS para el ico
img = icon_heart_big().resize((256, 256))
out = os.path.join(ROOT, "assets", "halfyear.ico")
img.save(out, sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128),
                     (256, 256)])
print("icono:", out)
_ = C

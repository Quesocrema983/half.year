"""Genera los PNG procedurales (wallpaper e iconos) antes de empaquetar."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src.assets import ensure_assets  # noqa: E402

ensure_assets()
print("assets listos en", os.path.join(ROOT, "assets", "img"))

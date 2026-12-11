"""Construye HALF.YEAR.exe con PyInstaller.

Uso: python build.py
Requiere: pip install -r requirements.txt pyinstaller

Design portable: la musica (mp3/ogg/wav) NUNCA se empaqueta dentro del
exe; vive en content/music/ junto al ejecutable. El exe lleva el resto
de content/ (playlist, mensajes, carta, ...) y los assets.
"""
import os
import shutil
import sys

import PyInstaller.__main__

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
sep = os.pathsep


def _stage_content():
    """Copia content/ a build/content_stage sin archivos de audio."""
    src = os.path.join(ROOT, "content")
    stage = os.path.join(ROOT, "build", "content_stage")
    shutil.rmtree(stage, ignore_errors=True)
    os.makedirs(stage)
    audio = (".mp3", ".ogg", ".wav", ".flac", ".m4a")
    for name in os.listdir(src):
        s = os.path.join(src, name)
        d = os.path.join(stage, name)
        if os.path.isdir(s):
            os.makedirs(d)
            for f in os.listdir(s):
                if not f.lower().endswith(audio):
                    shutil.copy2(os.path.join(s, f), os.path.join(d, f))
        else:
            shutil.copy2(s, d)
    return stage


CONTENT_STAGE = _stage_content()

args = [
    "main.py",
    "--name", "HALF.YEAR",
    "--noconfirm",
    "--clean",
    "--onefile",
    "--windowed",
    "--icon", os.path.join(ROOT, "assets", "halfyear.ico"),
    "--add-data", f"{os.path.join(ROOT, 'assets')}{sep}assets",
    "--add-data", f"{CONTENT_STAGE}{sep}content",
    "--hidden-import", "mutagen",
    "--collect-all", "mutagen",
    "--distpath", "dist",
    "--workpath", "build",
    "--specpath", "build",
]
print("PyInstaller:", " ".join(args))
PyInstaller.__main__.run(args)
print("Listo:", os.path.join(ROOT, "dist", "HALF.YEAR.exe"))

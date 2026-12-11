#!/usr/bin/env python3
"""Genera content/playlist.json desde los mp3 de content/music/.

- Orden: fecha de modificacion de los archivos (el orden en que se
  descargaron de la playlist real).
- Titulo y artista: tags ID3 del mp3 (los nombres reales); si un archivo
  no tiene tags, se deducen del nombre "Artista - Titulo (...)".

Se puede volver a correr cuando quieras tras anadir/quitar mp3; si
prefieres otro orden, mueve las lineas a mano en content/playlist.json.
"""
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MUSIC = os.path.join(ROOT, "content", "music")
OUT = os.path.join(ROOT, "content", "playlist.json")

PLAYLIST_NAME = "nosotras (half.year version)"
SPOTIFY_URL = "https://open.spotify.com/playlist/7nhTo8CktodDFjSrIZ0bwH"


def meta_from_filename(fn):
    base = os.path.splitext(fn)[0]
    base = base.replace(" (SPOTISAVER)", "").strip()
    if " - " in base:
        artist, title = base.split(" - ", 1)
        return title.strip(), artist.strip()
    return base, ""


def id3_meta(path):
    try:
        from mutagen.id3 import ID3
        t = ID3(path)
        title = str(t.get("TIT2", "")).strip()
        artist = str(t.get("TPE1", "")).strip().replace("/", ", ")
        return title, artist
    except Exception:
        return "", ""


def main():
    files = sorted(glob.glob(os.path.join(MUSIC, "*.mp3")),
                   key=os.path.getmtime)
    if not files:
        raise SystemExit("no hay mp3 en content/music/")
    tracks = []
    for p in files:
        fn = os.path.basename(p)
        title, artist = id3_meta(p)
        if not title or not artist:
            ft, fa = meta_from_filename(fn)
            title = title or ft
            artist = artist or fa
        tracks.append(dict(title=title, artist=artist, file=fn))
    data = dict(name=PLAYLIST_NAME, spotify_url=SPOTIFY_URL,
                playlist=tracks)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"{len(tracks)} canciones -> {OUT}")
    for i, t in enumerate(tracks, 1):
        print(f"{i:2d}. {t['title']} -- {t['artist']}")


if __name__ == "__main__":
    main()

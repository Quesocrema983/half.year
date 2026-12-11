"""Carga TODO el contenido personal desde content/ (editable sin tocar codigo)."""
import json
import os
import re

from src import config as C


def _read_json(name):
    p = C.content_path(name)
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


def load_messages():
    return _read_json("messages.json").get("messages", [])


def load_things():
    return _read_json("things.json").get("things", [])


def load_playlist():
    return _read_json("playlist.json").get("playlist", [])


def load_playlist_meta():
    """Toda la playlist.json: name, spotify_url y playlist.

    spotify_url es el enlace a la playlist real de Spotify: el boton
    "Abrir en Spotify real" del reproductor lo abre en el navegador.
    """
    try:
        return _read_json("playlist.json")
    except Exception:
        return {}


def load_tricks():
    return _read_json("calculator_tricks.json").get("tricks", {})


def load_important():
    return _read_json("important.json")


def load_letter():
    """Devuelve dict(title, segments): segmentos (texto, link_id|None).

    Formato: la frase clickeable se envuelve [[asi]]; despues de la llave
    puede venir -> mensaje #N (eso es instruccion, no se muestra).
    La primera linea puede ser "# Titulo" y se usa como titulo del documento.
    """
    p = C.content_path("letter.txt")
    with open(p, "r", encoding="utf-8") as f:
        raw = f.read()
    title = "Love.letter"
    if raw.startswith("# "):
        first, _, rest = raw.partition("\n")
        title = first[2:].strip()
        raw = rest
    segments = []
    pos = 0
    for m in re.finditer(r"\[\[(.+?)\]\](?:\s*->\s*mensaje\s*#?(\d+))?", raw):
        if m.start() > pos:
            segments.append((raw[pos:m.start()], None))
        segments.append((m.group(1), int(m.group(2)) if m.group(2) else None))
        pos = m.end()
    if pos < len(raw):
        segments.append((raw[pos:], None))
    return {"title": title, "segments": segments}


# ---------------------------------------------------------------- capturas reales
MESES = ("ene", "feb", "mar", "abr", "may", "jun",
         "jul", "ago", "sep", "oct", "nov", "dic")

_SHOT_RE = re.compile(
    r"^(\d{4})-(\d{1,2})-(\d{1,2})(?:[_\-](\d+))?(?:[_\-](.+?))?"
    r"\.(png|jpe?g|webp|bmp)$", re.IGNORECASE)


def fecha_es(iso):
    """'2026-06-12' -> '12 jun 2026' (devuelve la entrada si no parsea)."""
    try:
        y, m, d = iso.split("-")
        return f"{int(d)} {MESES[int(m) - 1]} {int(y)}"
    except Exception:
        return iso


def load_screenshots():
    """Capturas reales del chat desde content/screenshots/.

    Nombre de archivo (ver content/screenshots/LEEME.txt):
        AAAA-MM-DD.png             una captura de ese dia
        AAAA-MM-DD_2.png           segunda captura del mismo dia
        AAAA-MM-DD_2_mi texto.png  con caption opcional (_ = espacio)

    Devuelve una lista ordenada por (fecha, numero) con dicts:
    path, date ('AAAA-MM-DD'), idx, caption.
    """
    folder = C.content_path("screenshots")
    if not os.path.isdir(folder):
        return []
    out = []
    for fn in os.listdir(folder):
        m = _SHOT_RE.match(fn)
        if not m:
            continue
        y, mo, d = m.group(1), int(m.group(2)), int(m.group(3))
        cap = (m.group(5) or "").replace("_", " ").strip(" -")
        out.append(dict(path=os.path.join(folder, fn),
                        date=f"{y}-{mo:02d}-{d:02d}",
                        idx=int(m.group(4) or 1), caption=cap))
    out.sort(key=lambda s: (s["date"], s["idx"]))
    return out

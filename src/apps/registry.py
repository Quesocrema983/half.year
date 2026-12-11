"""Registro de las 8 aplicaciones del escritorio.

El orden aqui es el orden de los iconos, del menu Programas y de la taskbar.
`size` es el tamano TOTAL de la ventana (incluye cromo: titulo+menus+estado).
"""
import pygame  # noqa: F401  (requerido por algunos cuerpos al importar)

from src import config as C  # noqa: F401

APPS = [
    dict(
        id="messages", label_lines=["Messages.exe"], title="Messages",
        icon="messages", size=(640, 560),
        desc="Tus recuerdos favoritos: los mensajes de ella, con tus notas de esos dias.",
    ),
    dict(
        id="love_letter", label_lines=["Love.", "letter.doc"],
        title="Love.letter - WordPad", icon="letter", size=(720, 620),
        desc="La carta. Las frases marcadas te llevan al recuerdo exacto dentro de Messages.",
    ),
    dict(
        id="spotify", label_lines=["Spotify.exe"],
        title="Spotify (edicion 6 meses)", icon="spotify", size=(660, 570),
        desc="La playlist nueva del mes 6, en version reproductor de epoca.",
    ),
    dict(
        id="minecraft", label_lines=["Minecraft.exe"],
        title="Minecraft de Temu", icon="minecraft", size=(760, 590),
        desc="3 niveles: el loot perdido, los obstaculos random y la casita del futuro.",
    ),
    dict(
        id="calendar", label_lines=["Calendar.exe"], title="Calendar",
        icon="calendar", size=(560, 500),
        desc="El dia 12 marcado y el contador exacto de nosotros, al segundo.",
    ),
    dict(
        id="calculator", label_lines=["calculator.exe"], title="Calculator",
        icon="calculator", size=(340, 490),
        desc="Una calculadora normal... con sus trucos.",
    ),
    dict(
        id="things", label_lines=["Things.exe"], title="Things",
        icon="things", size=(600, 500),
        desc="Cositas aleatorias tuyas que su cerebro guardo sin razon aparente.",
    ),
    dict(
        id="important", label_lines=["important"],
        title="important", icon="important", size=(580, 545),
        desc="Un archivo cualquiera. No hay nada que ver aqui.",
    ),
]

APP_BY_ID = {a["id"]: a for a in APPS}


def make_body(app_id, app):
    """Crea el cuerpo real de cada app (import diferido para evitar ciclos)."""
    if app_id == "messages":
        from src.apps.messages_app import MessagesBody
        return MessagesBody(app)
    if app_id == "love_letter":
        from src.apps.letter_app import LetterBody
        return LetterBody(app)
    if app_id == "spotify":
        from src.apps.spotify_app import SpotifyBody
        return SpotifyBody(app)
    if app_id == "calendar":
        from src.apps.calendar_app import CalendarBody
        return CalendarBody(app)
    if app_id == "calculator":
        from src.apps.calculator_app import CalculatorBody
        return CalculatorBody(app)
    if app_id == "things":
        from src.apps.things_app import ThingsBody
        return ThingsBody(app)
    if app_id == "important":
        from src.apps.mail_app import MailBody
        return MailBody(app)
    if app_id == "minecraft":
        from src.apps.minecraft_app import MinecraftBody
        return MinecraftBody(app)
    raise KeyError(app_id)

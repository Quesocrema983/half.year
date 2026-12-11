# HALF.YEAR — the six-month operating system

Un regalo de 6 meses para Mia: un "sistema operativo" retro completo,
estilo **Windows 98 con paleta rosa**, compilado a un único `HALF.YEAR.exe`.

## Como esta armado este repo

El codigo vive comprimido dentro de `parts/` (10 partes base64 del
tarball `source.tar.gz`, sha256 `6e6c96560a93672cf387c83e0ae05981c662ad7b47f9422ccf8a0d335c993247`).
Los mp3 NO entran al repo (300 MB: el exe los busca en una carpeta al
lado, ver abajo) y los binarios (PNG, fuentes, icono) se regeneran solos
en cada build.

Para leer o editar el codigo:

```bash
cat parts/source.b64.* | base64 -d > source.tar.gz
tar xzf source.tar.gz       # crea main.py, src/, content/, scripts/...
```

En cada push a `main`, el workflow reensambla las partes, **verifica el
sha256**, extrae el codigo y compila el exe con PyInstaller
(windows-latest), publicando el release `v6-months`.

## Que incluye

- **Arranque autentico**: BIOS POST (conteo de memoria, deteccion de
  "discos" con nombres del proyecto), fase DOS con barra de corazones,
  splash con cielo de nubes y chime de arranque sintetizado, y dialogo
  de Bienvenida clasico.
- **Escritorio Chicago Pink**: biseles Win98 reales (2px), tipografia
  pixel W95F (recreacion libre de MS Sans Serif, licencia OFL), iconos
  pixel-art 32x32, wallpaper con marca de agua, efecto CRT sutil (F8),
  capturas de pantalla (F12).
- **Taskbar clasica**: boton Inicio con bandera rosa, quick launch,
  botones de ventana con estados, bandeja hundida con volumen, corazon
  y reloj (clic en el reloj abre el calendario).
- **Menu Inicio** con franja lateral, submenu Programas, Favoritos,
  Buscar, Ayuda, Ejecutar... (prueba a ejecutar `amor` o `mia`) y
  Apagar (con reinicio y pantalla naranja clasica).
- **Ventanas reales**: mover, redimensionar, minimizar, maximizar,
  menus desplegables con aceleradores, barras de estado, scrollbars
  clasicas y animacion zoom-rect al abrir/cerrar.
- **8 aplicaciones** con sonido retro generado por sintesis (numpy):
  Messages, Love.letter (WordPad), Spotify (reproductor de epoca),
  Minecraft de Temu (3 niveles), Calendar (contador al segundo),
  Calculator (con trucos), Things e important (descubrelo tu sola).
- **Easter eggs**: teclea `mia` o `te amo` en el escritorio, `inf+inf`
  en la calculadora, clic en el corazon de la bandeja, salvapantallas
  "6 MESES" estilo DVD a los 45 s... y el momento exacto del 12.12 a
  las 12:14.

## Contenido personal (content/)

Todo el contenido se edita sin tocar codigo. Tras cada push a `main`,
GitHub Actions recompila el `.exe` y actualiza el release `v6-months`.

- `letter.txt` — la carta. Las frases `[[asi]]->mensaje #N` son
  clickeables y abren ese recuerdo en Messages.
- `messages.json` — la historia real del chat (86 mensajes transcritos de
  los screenshots, ordenados por fecha). Cada mensaje: `date` (fecha en
  español), `from` (`mia` = burbuja blanca a la izquierda, `tu` = burbuja
  rosa a la derecha, `recuerdo` = tarjeta enlazable desde la carta),
  `text` y opcionalmente `reaction` (badge de corazon) y `note` (nota
  adherida estilo post-it).
  Los emojis que soporta el chat: `❤️ 💔 🥺 🥹 🙏 🙁` (pixel-art propio).
- `things.json` — las cositas (una por linea).
- `playlist.json` — `name` (nombre mostrado), `spotify_url` (el boton
  "Abrir en Spotify real" del reproductor lo abre en el navegador) y la
  lista de canciones. Ya viene generada con las 34 canciones de
  "nosotras (half.year version)" en el orden real; para regenerarla:
  `python scripts/build_playlist.py`.
- `calculator_tricks.json` — resultados secretos (clave = operacion).
- `important.json` — la invitacion secreta.

La musica no se sube al repo: viaja en una carpeta `content/music` junto
al `.exe` (ver abajo), asi el arranque es instantaneo.

## La musica junto al .exe (distribucion portable)

El `.exe` compilado lleva TODO dentro (carta, mensajes, calendario,
calculadora, arte, sonidos...) menos los mp3, que son 300 MB: meterlos
adentro haria que tarde 20-30 s en arrancar cada vez. En su lugar, el
exe busca las canciones en `content/music` **a su lado**:

```
HALF.YEAR/               <- la carpeta del regalo
├── HALF.YEAR.exe        <- del release de GitHub
└── content/
    └── music/           <- los 34 mp3 (nombres exactos de playlist.json)
```

Con eso basta: doble clic en `HALF.YEAR.exe` y la playlist suena entera.
Sin la carpeta, todo lo demas funciona igual y el reproductor avisa
donde poner los mp3.

## Desarrollo

```bash
pip install -r requirements.txt
python main.py          # F11 pantalla completa
```

Pruebas headless:

```bash
python scripts/test_interaccion.py   # 54 pruebas de interaccion
```

## Compilar el .exe (GitHub Actions)

1. Este proyecto vive en `github.com/Quesocrema983/half.year`.
2. Cada push a `main` compila con PyInstaller (windows-latest) y publica
   el release `v6-months` con `HALF.YEAR.exe`.
3. Descarga el exe desde la pestaña **Releases** del repo y ponlo junto a
   la carpeta `content/music` (ver seccion anterior).

Los PNG de `assets/img/` se regeneran solos (no se commitean). La fuente
pixel `W95F.otf` (OFL) viaja como texto en `assets/fonts/W95F.otf.b64`
y se reconstruye sola al ejecutar `ensure_assets()` (arranque, CI y
generacion de icono).

## Notas tecnicas

- Python + pygame-ce, resolucion virtual 1280x720 escalada.
- Todo el arte es procedural (PIL): sin assets con copyright.
- Sonidos sintetizados con numpy al vuelo: cero archivos de audio.
- Fuente pixel: W95FA de Idrees (dafont), SIL OFL 1.1 — incluida en
  `assets/fonts/W95F.otf` con su licencia.

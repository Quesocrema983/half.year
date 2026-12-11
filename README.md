# HALF.YEAR — the six-month operating system

Un regalo de 6 meses para Mia: un "sistema operativo" retro completo,
estilo **Windows 98 con paleta rosa**, compilado a un único `HALF.YEAR.exe`.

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
- **Easter eggs**: teclea `mia` en el escritorio, `inf+inf` en la
  calculadora, clic en el corazon de la bandeja...

## Contenido personal (content/)

Todo el contenido se edita sin tocar codigo. Tras cada push a `main`,
GitHub Actions recompila el `.exe` y actualiza el release `v6-months`.

- `letter.txt` — la carta. Las frases `[[asi]]->mensaje #N` son
  clickeables y abren ese recuerdo en Messages.
- `messages.json` — la historia real del chat (85 mensajes transcritos de
  los screenshots, ordenados por fecha). Cada mensaje: `date` (fecha en
  español), `from` (`mia` = gris oscuro / izquierda, `tu` = azul /
  derecha, `recuerdo` = tarjeta enlazable desde la carta), `text` y
  opcionalmente `reaction` (badge de corazon) y `note` (nota adherida).
  Los emojis que soporta el chat: `❤️ 💔 🥺 🥹 🙏 🙁` (pixel-art propio).
- `things.json` — las cositas (una por linea).
- `playlist.json` — `name` (nombre mostrado), `spotify_url` (el boton
  "Abrir en Spotify real" del reproductor lo abre en el navegador) y la
  lista de canciones. Ya viene generada con las 33 canciones de
  "nosotras (half.year version)" en el orden real; para regenerarla:
  `python scripts/build_playlist.py`.
- `content/music/*.mp3` — las canciones; el campo `file` de cada cancion
  de `playlist.json` debe coincidir con el nombre del archivo.
- `content/screenshots/` — capturas reales del chat. Nombrarlas
  `AAAA-MM-DD.png`; varias del mismo dia `AAAA-MM-DD_2.png`; caption
  opcional `AAAA-MM-DD_2_mi texto.png`. Aparecen solas en la pestana
  "Capturas reales" de Messages (ver `LEEME.txt` ahi mismo).
- `calculator_tricks.json` — resultados secretos (clave = operacion).
- `important.json` — la invitacion secreta.

IMPORTANTE: si el repo es publico, las canciones (mp3) y las capturas
del chat quedan visibles para cualquiera. Antes de subirlas, haz el repo
privado: Settings -> General -> Danger Zone -> Change visibility.

## Desarrollo

```bash
pip install -r requirements.txt
python main.py          # F11 pantalla completa
```

Pruebas headless:

```bash
python ../scripts/test_interaccion.py   # 54 pruebas de interaccion
```

## Compilar el .exe (GitHub Actions)

1. Este proyecto vive en `github.com/Quesocrema983/half.year`.
2. Cada push a `main` compila con PyInstaller (windows-latest) y publica
   el release `v6-months` con `HALF.YEAR.exe`.
3. Descarga el exe desde la pestaña **Releases** del repo.

Los PNG de `assets/img/` se regeneran solos (no se commitean). La fuente
pixel `W95F.otf` (OFL) viaja como texto en `assets/fonts/W95F.otf.b64`
y se reconstruye sola al ejecutar `ensure_assets()` (arranque, CI y
generacion de icono), porque esta herramienta no commitea binarios.

## Notas tecnicas

- Python + pygame-ce, resolucion virtual 1280x720 escalada.
- Todo el arte es procedural (PIL): sin assets con copyright.
- Sonidos sintetizados con numpy al vuelo: cero archivos de audio.
- Fuente pixel: W95FA de Idrees (dafont), SIL OFL 1.1 — incluida en
  `assets/fonts/W95F.otf` con su licencia.

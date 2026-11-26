# Susurro

**Dictado por voz 100 % local para Windows, macOS y Linux.**
Mantené `Ctrl + Espacio` en cualquier app, hablá, soltá: el texto aparece donde está el cursor.
Nada de audio sale de tu computadora.

## Qué tiene

- **Atajo global configurable**: por defecto `Ctrl + Espacio`, cambialo a la combinación que quieras.
- **Dos modos**: *mantener para hablar* o *presionar para empezar / presionar para terminar*.
- **Modelos Whisper locales** (faster-whisper / CTranslate2), descargables desde la app:

  | Modelo | Tamaño | Velocidad | Precisión | Notas |
  | --- | --- | --- | --- | --- |
  | Tiny | 75 MB | ●●●●● | ●○○○○ | PCs muy modestas |
  | Base | 145 MB | ●●●●● | ●●○○○ | |
  | **Small** | **484 MB** | ●●●●○ | ●●●●○ | **Recomendado** |
  | Large v3 Turbo | 1,6 GB | ●●●○○ | ●●●●● | Ideal con GPU |
  | Medium | 1,5 GB | ●●○○○ | ●●●●○ | |
  | Large v3 | 3,1 GB | ●○○○○ | ●●●●● | Solo con GPU |
  | Distil Large v3 | 1,5 GB | ●●●●○ | ●●●●○ | Solo inglés |

  También podés cargar **cualquier carpeta de modelo propio** en formato CTranslate2.
- **GPU NVIDIA automática** (CUDA) si está disponible; si no, CPU con int8.
- **Pegado automático** en la app activa, restaurando lo que tenías en el portapapeles.
- **Indicador flotante** con la onda de tu voz, que nunca roba el foco.
- **Historial** con botón de copiar, idioma fijo o automático, vocabulario personalizado,
  elección de micrófono, sonidos, bandeja del sistema e instancia única.

## Descargar

Andá a [Releases](../../releases) y bajá:

- **Windows**: `Susurro-Windows-Setup.exe`
- **macOS** (Apple Silicon): `Susurro-macOS.dmg` → arrastrá a Aplicaciones.
  Como no está firmada, la primera vez: clic derecho → *Abrir*. Después dale permiso en
  *Ajustes del Sistema → Privacidad y seguridad* a **Micrófono**, **Accesibilidad** y **Monitoreo de entrada**.
- **Linux**: `Susurro-Linux-x86_64.tar.gz` → descomprimí y ejecutá `Susurro/Susurro`.
  Necesita `sudo apt install libportaudio2`. El atajo global requiere sesión **X11** (en Wayland no funciona todavía).

La primera vez la app te lleva a **Modelos**: tocá *Descargar* en **Small** y listo.

## Correr desde el código

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   ·   macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

Prueba sin micrófono: `python tools/selftest.py audio.wav small`

## Compilar

```bash
pip install pyinstaller pillow
python tools/make_icons.py
pyinstaller --noconfirm susurro.spec
```

Al subir un tag `v*` (por ejemplo `git tag v1.0.0 && git push --tags`), GitHub Actions compila
los tres sistemas y publica los instaladores en Releases.

## Dónde guarda las cosas

| | Windows | macOS | Linux |
| --- | --- | --- | --- |
| Ajustes | `%LOCALAPPDATA%\susurro` | `~/Library/Application Support/susurro` | `~/.config/susurro` |
| Modelos e historial | `%LOCALAPPDATA%\susurro\models` | `~/Library/Application Support/susurro/models` | `~/.local/share/susurro/models` |

## Licencia

MIT

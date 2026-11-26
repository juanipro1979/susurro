# -*- mode: python ; coding: utf-8 -*-
# PyInstaller: pyinstaller susurro.spec  (genera dist/Susurro[.app])
import sys
from PyInstaller.utils.hooks import collect_all, collect_submodules

datas, binaries, hiddenimports = [], [], []
for pkg in ("faster_whisper", "ctranslate2", "onnxruntime", "tokenizers", "_sounddevice_data"):
    try:
        d, b, h = collect_all(pkg)
        datas += d; binaries += b; hiddenimports += h
    except Exception:
        pass
hiddenimports += collect_submodules("pynput")
hiddenimports += ["PySide6.QtMultimedia", "PySide6.QtNetwork"]

icon = {"win32": "assets/icon.ico", "darwin": "assets/icon.icns"}.get(sys.platform, "assets/icon.png")

a = Analysis(
    ["run.py"],
    binaries=binaries,
    datas=datas + [("assets/icon.png", "assets")],
    hiddenimports=hiddenimports,
    excludes=["tkinter", "matplotlib", "torch", "PySide6.QtWebEngineCore", "PySide6.Qt3DCore"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="Susurro",
    console=False,
    icon=icon,
    argv_emulation=False,
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="Susurro")

if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name="Susurro.app",
        icon=icon,
        bundle_identifier="io.github.susurro",
        info_plist={
            "CFBundleShortVersionString": "1.0.0",
            "NSMicrophoneUsageDescription": "Susurro usa el micrófono para transcribir tu voz localmente.",
            "NSAppleEventsUsageDescription": "Susurro pega el texto dictado en la app activa.",
            "LSUIElement": False,
            "NSHighResolutionCapable": True,
        },
    )

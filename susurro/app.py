"""Punto de entrada: conecta atajo, grabación, motor, UI y bandeja."""
from __future__ import annotations

import sys
import threading
import wave
from datetime import datetime

import numpy as np
from PySide6.QtCore import QObject, Qt, QUrl, Signal
from PySide6.QtGui import QAction
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication, QMenu, QMessageBox, QSystemTrayIcon

from . import models
from .audio import Recorder
from .config import APP_ID, APP_NAME, DATA_DIR, History, Settings
from .engine import Engine
from .hotkey import HotkeyListener
from .inserter import insert_text
from .ui import style
from .ui.main_window import MainWindow
from .ui.overlay import Overlay

_SERVER = f"{APP_ID}-single-instance"


def _make_click(path, freq: float, dur: float = 0.07) -> None:
    sr = 44100
    t = np.linspace(0, dur, int(sr * dur), False)
    env = np.exp(-t * 55)
    wav = (np.sin(2 * np.pi * freq * t) * env * 0.35 * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(wav.tobytes())


class Controller(QObject):
    download_done = Signal(str, str)  # model_id, error ("" si ok)

    def __init__(self, app: QApplication) -> None:
        super().__init__()
        self.app = app
        self.settings = Settings.load()
        self.history = History()
        self.recorder = Recorder()
        self.engine = Engine()
        self.hotkeys = HotkeyListener(self.settings.hotkey.tokens)
        self.downloads: set[str] = set()
        self._paste_after = True
        self._state = "none"

        self.overlay = Overlay(lambda: self.recorder.level)
        self.window = MainWindow(self)
        self._setup_tray()
        self._setup_sounds()

        self.engine.status.connect(self._on_engine_status)
        self.engine.transcribed.connect(self._on_transcribed)
        self.hotkeys.activated.connect(self._on_hotkey_down)
        self.hotkeys.released.connect(self._on_hotkey_up)
        self.download_done.connect(self._on_download_done)
        self.window.closing.connect(self.quit)
        self.hotkeys.start()

        if self._load_current_model():
            if not self.settings.start_hidden or not self.tray_available():
                self.window.show()
        else:
            self._on_engine_status("none", "Descargá un modelo para empezar")
            self.window.go_models()
            self.window.show()

    # ---------- modelo ----------
    def _model_path(self) -> str | None:
        s = self.settings
        if s.model == "custom":
            return s.custom_model_path if models.is_valid_model_dir(s.custom_model_path) else None
        return str(models.model_dir(s.model)) if models.is_downloaded(s.model) else None

    def _load_current_model(self) -> bool:
        path = self._model_path()
        if not path:
            return False
        self.engine.load(path, self.settings.device, f"{path}|{self.settings.device}")
        return True

    def select_model(self, model_id: str) -> None:
        self.settings.model = model_id
        self.settings.save()
        self._load_current_model()
        self.window.models.refresh()
        self.window.refresh_model_label()

    def select_custom(self, path: str) -> None:
        self.settings.model = "custom"
        self.settings.custom_model_path = path
        self.select_model("custom")

    def download_model(self, model_id: str) -> None:
        if model_id in self.downloads:
            return
        self.downloads.add(model_id)
        self.window.models.refresh()

        def run():
            try:
                models.download(model_id)
                self.download_done.emit(model_id, "")
            except Exception as e:
                self.download_done.emit(model_id, str(e) or e.__class__.__name__)

        threading.Thread(target=run, daemon=True).start()

    def _on_download_done(self, model_id: str, err: str) -> None:
        self.downloads.discard(model_id)
        if err:
            QMessageBox.warning(self.window, "No se pudo descargar",
                                f"Revisá tu conexión e intentá de nuevo.\n\n{err}")
            self.window.models.refresh()
            return
        # primer modelo, o el usuario no tiene ninguno cargado: usarlo directamente
        if not self.engine.ready or self._model_path() is None:
            self.select_model(model_id)
        self.window.models.refresh()
        self.tray.showMessage(APP_NAME, f"{models.BY_ID[model_id].name} listo para usar.",
                              style.app_icon(), 3000) if self.tray_available() else None

    # ---------- ajustes ----------
    def set_setting(self, key: str, value, reload: bool = False) -> None:
        setattr(self.settings, key, value)
        self.settings.save()
        if key == "mode":
            self.window.home.refresh_hotkey()
        if reload:
            self._load_current_model()

    def set_hotkey(self, tokens: list[str], label: str) -> None:
        self.settings.hotkey.tokens = list(tokens)
        self.settings.hotkey.label = label
        self.settings.save()
        self.hotkeys.set_tokens(tokens)
        self.window.hotkey.refresh()
        self.window.home.refresh_hotkey()
        self._update_tray_tip()

    # ---------- grabación ----------
    def _on_hotkey_down(self) -> None:
        if self.settings.mode == "hold":
            self.start_recording(paste=True)
        elif self.recorder.recording:
            self.stop_recording()
        else:
            self.start_recording(paste=True)

    def _on_hotkey_up(self) -> None:
        if self.settings.mode == "hold" and self.recorder.recording:
            self.stop_recording()

    def toggle_from_ui(self) -> None:
        if self.recorder.recording:
            self.stop_recording()
        else:
            # desde la ventana no tiene sentido pegar (el foco está acá): solo copiar
            self.start_recording(paste=False)

    def start_recording(self, paste: bool) -> None:
        if self.recorder.recording:
            return
        if not self.engine.ready:
            msg = "Descargando modelo…" if self.downloads else "Elegí un modelo en «Modelos»"
            if self.tray_available():
                self.tray.showMessage(APP_NAME, f"Todavía no hay modelo listo. {msg}", style.app_icon(), 2500)
            return
        try:
            self.recorder.start(self.settings.input_device)
        except Exception as e:
            self._on_engine_status("error", f"Micrófono no disponible: {e}")
            return
        self._paste_after = paste
        self._play("start")
        self._set_visual("rec", "Escuchando…")
        if self.settings.show_overlay:
            self.overlay.show_state("rec")

    def stop_recording(self) -> None:
        if not self.recorder.recording:
            return
        audio = self.recorder.stop()
        self._play("stop")
        self._set_visual("busy", "Transcribiendo…")
        if self.settings.show_overlay:
            self.overlay.show_state("busy")
        self.engine.transcribe(audio, self.settings.language, self.settings.initial_prompt, self._paste_after)

    def _on_transcribed(self, text: str, secs: float, dt: float, paste: bool) -> None:
        self.overlay.hide_overlay()
        if text:
            out = text + (" " if self.settings.trailing_space else "")
            insert_text(out, paste=paste and self.settings.auto_paste, restore=self.settings.restore_clipboard and paste)
            self.history.add(text, secs, datetime.now().strftime("%d/%m %H:%M"))
            self.window.home.refresh_history()
        self._set_visual("ready", f"Listo · {secs:.1f} s en {dt:.1f} s")

    def _on_engine_status(self, state: str, msg: str) -> None:
        if state in ("ready", "error", "none") and not self.recorder.recording:
            self.overlay.hide_overlay()
        if self.recorder.recording and state == "ready":
            return  # no pisar el estado de grabación
        self._set_visual(state, msg)
        if state == "ready":
            self.window.models.refresh()

    def _set_visual(self, state: str, msg: str) -> None:
        self._state = state
        self.window.home.set_status(state, msg)
        if hasattr(self, "tray"):
            self.tray.setIcon(style.app_icon(recording=state == "rec"))

    # ---------- sonidos ----------
    def _setup_sounds(self) -> None:
        self._sfx = {}
        try:
            from PySide6.QtMultimedia import QSoundEffect
            for name, freq in (("start", 880), ("stop", 620)):
                p = DATA_DIR / f"{name}.wav"
                if not p.exists():
                    _make_click(p, freq)
                fx = QSoundEffect(self)
                fx.setSource(QUrl.fromLocalFile(str(p)))
                fx.setVolume(0.5)
                self._sfx[name] = fx
        except Exception:
            self._sfx = {}

    def _play(self, name: str) -> None:
        if self.settings.sounds and name in self._sfx:
            self._sfx[name].play()

    # ---------- bandeja ----------
    def tray_available(self) -> bool:
        return QSystemTrayIcon.isSystemTrayAvailable()

    def _setup_tray(self) -> None:
        self.tray = QSystemTrayIcon(style.app_icon(), self)
        menu = QMenu()
        show = QAction("Abrir Susurro", menu, triggered=self.show_window)
        rec = QAction("Dictar / detener", menu, triggered=lambda: self._on_hotkey_down()
                      if self.settings.mode == "toggle" else self.toggle_from_ui())
        quit_ = QAction("Salir", menu, triggered=self.quit)
        menu.addAction(show); menu.addAction(rec); menu.addSeparator(); menu.addAction(quit_)
        self._tray_menu = menu
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(lambda r: self.show_window()
                                    if r in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick) else None)
        self._update_tray_tip()
        if self.tray_available():
            self.tray.show()

    def _update_tray_tip(self) -> None:
        self.tray.setToolTip(f"{APP_NAME} — {self.settings.hotkey.label} para dictar")

    def notify_hidden(self) -> None:
        if not getattr(self, "_hidden_once", False):
            self._hidden_once = True
            self.tray.showMessage(APP_NAME, f"Sigo acá. Usá {self.settings.hotkey.label} para dictar.",
                                  style.app_icon(), 3000)

    def show_window(self) -> None:
        self.window.show()
        self.window.setWindowState(self.window.windowState() & ~Qt.WindowMinimized)
        self.window.raise_()
        self.window.activateWindow()

    def quit(self) -> None:
        try:
            self.hotkeys.stop()
            if self.recorder.recording:
                self.recorder.stop()
        finally:
            self.tray.hide()
            self.app.quit()


def main() -> int:
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(APP_NAME)
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(style.app_icon())
    app.setStyleSheet(style.QSS)

    # una sola instancia: si ya está abierta, mostrarla
    sock = QLocalSocket()
    sock.connectToServer(_SERVER)
    if sock.waitForConnected(300):
        sock.write(b"show")
        sock.waitForBytesWritten(300)
        return 0
    QLocalServer.removeServer(_SERVER)
    server = QLocalServer()
    server.listen(_SERVER)

    ctl = Controller(app)
    server.newConnection.connect(lambda: (server.nextPendingConnection(), ctl.show_window()))
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())

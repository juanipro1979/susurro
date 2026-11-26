"""Atajo global configurable (mantener o alternar) usando pynput."""
from __future__ import annotations

import threading

from pynput import keyboard
from PySide6.QtCore import QObject, Signal

from .config import IS_MAC

_ALIASES = {
    "ctrl_l": "ctrl", "ctrl_r": "ctrl",
    "shift_l": "shift", "shift_r": "shift",
    "alt_l": "alt", "alt_r": "alt", "alt_gr": "alt",
    "cmd_l": "cmd", "cmd_r": "cmd",
}
_MOD_ORDER = ["ctrl", "cmd", "alt", "shift"]
_PRETTY = {
    "ctrl": "Ctrl", "shift": "Shift", "alt": "Option" if IS_MAC else "Alt",
    "cmd": "Cmd" if IS_MAC else "Win", "space": "Espacio", "enter": "Enter",
    "tab": "Tab", "esc": "Esc", "backspace": "Borrar", "caps_lock": "Bloq Mayús",
    "up": "↑", "down": "↓", "left": "←", "right": "→",
    "page_up": "RePág", "page_down": "AvPág", "home": "Inicio", "end": "Fin",
    "insert": "Insert", "delete": "Supr", "menu": "Menú", "pause": "Pausa",
    "scroll_lock": "Bloq Despl", "print_screen": "ImprPant",
}


def token_of(key) -> tuple[str, str] | None:
    """Convierte una tecla de pynput en (token estable, etiqueta legible)."""
    if isinstance(key, keyboard.Key):
        name = _ALIASES.get(key.name, key.name)
        return name, _PRETTY.get(name, name.upper() if name.startswith("f") and name[1:].isdigit() else name.title())
    if isinstance(key, keyboard.KeyCode):
        ch = key.char
        printable = ch is not None and len(ch) == 1 and ch.isprintable()
        if key.vk is not None:
            if printable:
                label = ch.upper()
            elif 48 <= key.vk <= 90:
                label = chr(key.vk)
            else:
                label = f"Tecla {key.vk}"
            return f"vk:{key.vk}", label
        if printable:
            return f"k:{ch.lower()}", ch.upper()
    return None


def make_label(pairs: list[tuple[str, str]]) -> tuple[list[str], str]:
    pairs = sorted(dict(pairs).items(),
                   key=lambda p: (_MOD_ORDER.index(p[0]) if p[0] in _MOD_ORDER else 99))
    return [t for t, _ in pairs], " + ".join(lbl for _, lbl in pairs)


class HotkeyListener(QObject):
    activated = Signal()      # combinación completa presionada
    released = Signal()       # se soltó alguna tecla de la combinación
    captured = Signal(list, str)  # nuevo atajo capturado (tokens, etiqueta)

    def __init__(self, tokens: list[str]) -> None:
        super().__init__()
        self.tokens = set(tokens)
        self._down: dict[str, str] = {}
        self._active = False
        self._capturing = False
        self._cap: dict[str, str] = {}
        self._lock = threading.Lock()
        self._listener = keyboard.Listener(on_press=self._on_press, on_release=self._on_release)
        self._listener.daemon = True

    def start(self) -> None:
        self._listener.start()

    def stop(self) -> None:
        self._listener.stop()

    def set_tokens(self, tokens: list[str]) -> None:
        with self._lock:
            self.tokens = set(tokens)
            self._active = False

    def begin_capture(self) -> None:
        with self._lock:
            self._capturing = True
            self._cap = {}
            self._down.clear()

    def cancel_capture(self) -> None:
        with self._lock:
            self._capturing = False

    def _on_press(self, key) -> None:
        tk = token_of(key)
        if not tk:
            return
        with self._lock:
            self._down[tk[0]] = tk[1]
            if self._capturing:
                self._cap[tk[0]] = tk[1]
                return
            if not self._active and self.tokens and self.tokens.issubset(self._down):
                self._active = True
                fire = True
            else:
                fire = False
        if fire:
            self.activated.emit()

    def _on_release(self, key) -> None:
        tk = token_of(key)
        if not tk:
            return
        emit_release = emit_capture = None
        with self._lock:
            self._down.pop(tk[0], None)
            if self._capturing:
                if not self._down and self._cap:
                    self._capturing = False
                    emit_capture = make_label(list(self._cap.items()))
            elif self._active and tk[0] in self.tokens:
                self._active = False
                emit_release = True
        if emit_capture:
            self.captured.emit(*emit_capture)
        if emit_release:
            self.released.emit()

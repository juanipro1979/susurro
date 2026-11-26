"""Inserta el texto en la app que tiene el foco (portapapeles + pegar)."""
from __future__ import annotations

import time

from pynput.keyboard import Controller, Key
from PySide6.QtCore import QTimer
from PySide6.QtGui import QGuiApplication

from .config import IS_MAC

_kb = Controller()
_MODS = (Key.ctrl, Key.ctrl_l, Key.ctrl_r, Key.shift, Key.shift_l, Key.shift_r,
         Key.alt, Key.alt_l, Key.alt_r, Key.cmd, Key.cmd_l, Key.cmd_r)


def insert_text(text: str, paste: bool, restore: bool) -> None:
    """Debe llamarse desde el hilo de la UI."""
    cb = QGuiApplication.clipboard()
    previous = cb.text() if restore else None
    cb.setText(text)
    if not paste:
        return
    # soltar modificadores que el usuario aún pueda estar presionando (p. ej. Ctrl del atajo)
    for k in _MODS:
        try:
            _kb.release(k)
        except Exception:
            pass
    time.sleep(0.03)
    mod = Key.cmd if IS_MAC else Key.ctrl
    with _kb.pressed(mod):
        _kb.press("v")
        _kb.release("v")
    if restore and previous is not None:
        QTimer.singleShot(600, lambda: cb.setText(previous))

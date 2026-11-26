"""Píldora flotante que muestra el estado mientras dictás. Nunca toma el foco."""
from __future__ import annotations

import math
from collections import deque

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QGuiApplication, QPainter, QPainterPath
from PySide6.QtWidgets import QWidget

from . import style


class Overlay(QWidget):
    W, H = 296, 52

    def __init__(self, level_source) -> None:
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                         | Qt.WindowDoesNotAcceptFocus | Qt.WindowTransparentForInput)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setFixedSize(self.W, self.H)
        self._level = level_source
        self._levels: deque[float] = deque([0.0] * 22, maxlen=22)
        self._state = "rec"
        self._phase = 0.0
        self._timer = QTimer(self, interval=33, timeout=self._tick)

    def show_state(self, state: str) -> None:
        """state: rec | busy"""
        self._state = state
        if not self.isVisible():
            scr = QGuiApplication.screenAt(self.cursor().pos()) or QGuiApplication.primaryScreen()
            geo = scr.availableGeometry()
            self.move(geo.center().x() - self.W // 2, geo.bottom() - self.H - 48)
            self.show()
        self._timer.start()

    def hide_overlay(self) -> None:
        self._timer.stop()
        self.hide()
        self._levels.extend([0.0] * 22)

    def _tick(self) -> None:
        self._phase += 0.18
        self._levels.append(self._level() if self._state == "rec" else 0.0)
        self.update()

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(1, 1, self.W - 2, self.H - 2)
        path = QPainterPath()
        path.addRoundedRect(r, self.H / 2, self.H / 2)
        p.fillPath(path, QColor(18, 19, 25, 238))
        p.setPen(QColor(255, 255, 255, 28))
        p.drawPath(path)

        cy = self.H / 2
        # punto de estado
        if self._state == "rec":
            pulse = 0.65 + 0.35 * math.sin(self._phase)
            c = QColor(style.DANGER); c.setAlphaF(pulse)
            p.setPen(Qt.NoPen); p.setBrush(c)
            p.drawEllipse(QRectF(20, cy - 6, 12, 12))
        else:
            p.setPen(Qt.NoPen)
            for i in range(3):
                a = 0.3 + 0.7 * max(0.0, math.sin(self._phase - i * 0.9))
                c = QColor(style.ACCENT); c.setAlphaF(a)
                p.setBrush(c)
                p.drawEllipse(QRectF(16 + i * 9, cy - 3.5, 7, 7))

        # ondas
        x0, bw, gap = 50, 3, 2.6
        for i, lv in enumerate(self._levels):
            if self._state == "busy":
                lv = 0.12 + 0.1 * math.sin(self._phase + i * 0.5)
            h = max(3.0, lv * (self.H - 22))
            c = QColor(style.ACCENT_2 if self._state == "rec" else style.ACCENT)
            c.setAlphaF(0.45 + 0.55 * (i / len(self._levels)))
            p.setBrush(c)
            p.drawRoundedRect(QRectF(x0 + i * (bw + gap), cy - h / 2, bw, h), 1.5, 1.5)

        p.setPen(QColor(style.TEXT))
        f = QFont(self.font()); f.setPointSizeF(9.5); f.setBold(True)
        p.setFont(f)
        label = "Escuchando" if self._state == "rec" else "Transcribiendo"
        p.drawText(QRectF(184, 0, self.W - 196, self.H), Qt.AlignVCenter | Qt.AlignLeft, label)
        p.end()

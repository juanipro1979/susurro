"""Tema oscuro y utilidades de dibujo."""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap

BG = "#0e0f13"
SURFACE = "#16181e"
SURFACE_2 = "#1d2028"
BORDER = "#262a34"
TEXT = "#e8eaf0"
MUTED = "#8a90a0"
ACCENT = "#7c6cff"
ACCENT_2 = "#4fd1c5"
DANGER = "#ff5c7a"
OK = "#3ddc97"

QSS = f"""
* {{ font-family: "Segoe UI", "SF Pro Text", "Inter", "Ubuntu", sans-serif; font-size: 13px; color: {TEXT}; }}
QMainWindow, #root {{ background: {BG}; }}
#sidebar {{ background: {SURFACE}; border-right: 1px solid {BORDER}; }}
#brand {{ font-size: 18px; font-weight: 700; letter-spacing: 0.5px; }}
#brandSub {{ color: {MUTED}; font-size: 11px; }}
QPushButton#nav {{
    text-align: left; padding: 10px 14px; border: none; border-radius: 10px;
    background: transparent; color: {MUTED}; font-size: 13px; font-weight: 600;
}}
QPushButton#nav:hover {{ background: {SURFACE_2}; color: {TEXT}; }}
QPushButton#nav:checked {{ background: rgba(124,108,255,0.16); color: {TEXT}; }}
#pageTitle {{ font-size: 22px; font-weight: 700; }}
#pageSub {{ color: {MUTED}; font-size: 13px; }}
#card {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 14px; }}
#cardActive {{ background: {SURFACE}; border: 1px solid {ACCENT}; border-radius: 14px; }}
#muted {{ color: {MUTED}; }}
#small {{ color: {MUTED}; font-size: 11px; }}
#h2 {{ font-size: 15px; font-weight: 700; }}
#badge {{ background: rgba(79,209,197,0.15); color: {ACCENT_2}; border-radius: 8px; padding: 2px 8px; font-size: 11px; font-weight: 700; }}
#badgeWarn {{ background: rgba(255,92,122,0.13); color: {DANGER}; border-radius: 8px; padding: 2px 8px; font-size: 11px; font-weight: 700; }}
#keycap {{
    background: {SURFACE_2}; border: 1px solid {BORDER}; border-bottom: 3px solid #0a0b0e;
    border-radius: 9px; padding: 8px 14px; font-size: 16px; font-weight: 700;
}}
#statusPill {{ background: {SURFACE_2}; border-radius: 12px; padding: 4px 12px; font-size: 12px; font-weight: 600; }}
QPushButton {{
    background: {SURFACE_2}; border: 1px solid {BORDER}; border-radius: 9px; padding: 8px 14px; font-weight: 600;
}}
QPushButton:hover {{ border-color: #3a3f4c; background: #232733; }}
QPushButton:disabled {{ color: #555b69; }}
QPushButton#primary {{ background: {ACCENT}; border: none; color: white; }}
QPushButton#primary:hover {{ background: #8d7fff; }}
QPushButton#primary:disabled {{ background: #3b3570; color: #a9a3d9; }}
QPushButton#ghost {{ background: transparent; border: none; color: {MUTED}; padding: 6px 8px; }}
QPushButton#ghost:hover {{ color: {TEXT}; }}
QPushButton#danger {{ background: transparent; border: 1px solid {BORDER}; color: {DANGER}; }}
QComboBox, QLineEdit {{
    background: {SURFACE_2}; border: 1px solid {BORDER}; border-radius: 9px; padding: 7px 10px; min-height: 18px;
}}
QComboBox:focus, QLineEdit:focus {{ border-color: {ACCENT}; }}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox QAbstractItemView {{ background: {SURFACE_2}; border: 1px solid {BORDER}; selection-background-color: {ACCENT}; outline: 0; }}
QCheckBox, QRadioButton {{ spacing: 10px; }}
QCheckBox::indicator, QRadioButton::indicator {{ width: 18px; height: 18px; }}
QCheckBox::indicator {{ border-radius: 5px; border: 1px solid #3a3f4c; background: {SURFACE_2}; }}
QCheckBox::indicator:checked {{ background: {ACCENT}; border-color: {ACCENT}; image: none; }}
QRadioButton::indicator {{ border-radius: 9px; border: 1px solid #3a3f4c; background: {SURFACE_2}; }}
QRadioButton::indicator:checked {{ background: qradialgradient(cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 white, stop:0.35 white, stop:0.45 {ACCENT}, stop:1 {ACCENT}); border-color: {ACCENT}; }}
QProgressBar {{ background: {SURFACE_2}; border: none; border-radius: 4px; height: 8px; text-align: center; font-size: 1px; color: transparent; }}
QProgressBar::chunk {{ border-radius: 4px; background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {ACCENT}, stop:1 {ACCENT_2}); }}
QScrollArea {{ background: transparent; border: none; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: #2c303b; border-radius: 4px; min-height: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
QToolTip {{ background: {SURFACE_2}; color: {TEXT}; border: 1px solid {BORDER}; padding: 6px; }}
QMenu {{ background: {SURFACE}; border: 1px solid {BORDER}; padding: 6px; }}
QMenu::item {{ padding: 6px 18px; border-radius: 6px; }}
QMenu::item:selected {{ background: {SURFACE_2}; }}
"""


def app_icon_pixmap(size: int = 256, recording: bool = False) -> QPixmap:
    """Icono dibujado: burbuja degradada con ondas de voz."""
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    s = size
    r = QRectF(s * 0.06, s * 0.06, s * 0.88, s * 0.88)
    g = QLinearGradient(r.topLeft(), r.bottomRight())
    if recording:
        g.setColorAt(0, QColor("#ff7a93")); g.setColorAt(1, QColor("#ff4d6d"))
    else:
        g.setColorAt(0, QColor(ACCENT)); g.setColorAt(1, QColor(ACCENT_2))
    path = QPainterPath()
    path.addRoundedRect(r, s * 0.24, s * 0.24)
    p.fillPath(path, g)
    pen = QPen(QColor("white"))
    pen.setCapStyle(Qt.RoundCap)
    pen.setWidthF(s * 0.075)
    p.setPen(pen)
    heights = [0.18, 0.36, 0.52, 0.36, 0.18]
    for i, h in enumerate(heights):
        x = s * (0.26 + i * 0.12)
        p.drawLine(QPointF(x, s * (0.5 - h / 2)), QPointF(x, s * (0.5 + h / 2)))
    p.end()
    return pm


def app_icon(recording: bool = False) -> QIcon:
    ic = QIcon()
    for sz in (16, 24, 32, 48, 64, 128, 256):
        ic.addPixmap(app_icon_pixmap(sz, recording))
    return ic

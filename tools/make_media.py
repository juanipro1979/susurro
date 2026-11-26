"""Genera las imágenes del README (docs/) con datos de demostración.

uso: QT_QPA_PLATFORM=offscreen python tools/make_media.py
No usa tus ajustes ni tu historial reales.
"""
import math
import random
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PIL import Image  # noqa: E402
from PySide6.QtCore import QObject, QPoint, QPointF, QRectF, Qt, Signal  # noqa: E402
from PySide6.QtGui import (QColor, QFont, QImage, QLinearGradient, QPainter,  # noqa: E402
                           QPainterPath, QPen, QRadialGradient)
from PySide6.QtWidgets import QApplication, QWidget  # noqa: E402

from susurro.config import Settings  # noqa: E402
from susurro.ui import style  # noqa: E402

OUT = ROOT / "docs"
OUT.mkdir(exist_ok=True)

app = QApplication(sys.argv)
app.setStyleSheet(style.QSS)

from susurro.ui.main_window import MainWindow  # noqa: E402
from susurro.ui.overlay import Overlay  # noqa: E402

DEMO_HISTORY = [
    {"text": "Recordame mandarle el presupuesto a Lucía antes del viernes y confirmar la reunión del lunes a las diez.",
     "seconds": 6.4, "ts": "26/11 10:42"},
    {"text": "Hola equipo, ya subí la nueva versión. Cualquier cosa me avisan por acá.", "seconds": 4.1, "ts": "26/11 10:15"},
    {"text": "Lista del súper: tomates, pan, café y leche de almendras.", "seconds": 3.2, "ts": "26/11 09:58"},
    {"text": "La función debería devolver una lista vacía si no hay resultados.", "seconds": 3.6, "ts": "25/11 18:20"},
]


class FakeHotkeys(QObject):
    captured = Signal(list, str)

    def begin_capture(self): ...
    def set_tokens(self, t): ...


ctl = SimpleNamespace(
    settings=Settings(),
    history=SimpleNamespace(items=DEMO_HISTORY, clear=lambda: None),
    recorder=SimpleNamespace(level=0.0),
    engine=SimpleNamespace(ready=True),
    downloads=set(),
    hotkeys=FakeHotkeys(),
    toggle_from_ui=lambda: None, set_setting=lambda *a, **k: None, set_hotkey=lambda *a: None,
    select_model=lambda *a: None, download_model=lambda *a: None, select_custom=lambda *a: None,
    tray_available=lambda: False, notify_hidden=lambda: None,
)


def rounded(img: QImage, radius: int) -> QImage:
    out = QImage(img.size(), QImage.Format_ARGB32_Premultiplied)
    out.fill(Qt.transparent)
    p = QPainter(out)
    p.setRenderHint(QPainter.Antialiasing)
    path = QPainterPath()
    path.addRoundedRect(QRectF(0, 0, img.width(), img.height()), radius, radius)
    p.setClipPath(path)
    p.drawImage(0, 0, img)
    p.end()
    return out


def grab(widget: QWidget) -> QImage:
    return widget.grab().toImage()


# ---------- capturas de cada página ----------
win = MainWindow(ctl)
win.resize(1000, 700)
win.show()
app.processEvents()
win.home.set_status("ready", "Listo · CPU")
shots = {}
for idx, name in enumerate(("dictado", "modelos", "atajo", "ajustes")):
    win.nav_group.button(idx).setChecked(True)
    win.stack.setCurrentIndex(idx)
    app.processEvents()
    img = grab(win)
    shots[name] = img
    img.save(str(OUT / f"screen-{name}.png"))


def draw_overlay(p: QPainter, ov: Overlay, x: int, y: int) -> None:
    layer = QImage(ov.W, ov.H, QImage.Format_ARGB32_Premultiplied)
    layer.fill(Qt.transparent)
    ov.render(layer, QPoint(0, 0), renderFlags=QWidget.RenderFlag.DrawChildren)
    p.drawImage(x, y, layer)


def keycap(p: QPainter, x: float, y: float, text: str, pressed: bool) -> float:
    f = QFont("Segoe UI", 15, QFont.Bold)
    p.setFont(f)
    w = p.fontMetrics().horizontalAdvance(text) + 34
    off = 3 if pressed else 0
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#08090c"))
    p.drawRoundedRect(QRectF(x, y + 4, w, 46), 10, 10)
    p.setBrush(QColor(style.ACCENT) if pressed else QColor(style.SURFACE_2))
    p.drawRoundedRect(QRectF(x, y + off, w, 46), 10, 10)
    p.setPen(QColor("white"))
    p.drawText(QRectF(x, y + off, w, 46), Qt.AlignCenter, text)
    return w


def background(p: QPainter, w: int, h: int) -> None:
    g = QLinearGradient(0, 0, w, h)
    g.setColorAt(0, QColor("#0b0c10"))
    g.setColorAt(1, QColor("#121427"))
    p.fillRect(0, 0, w, h, g)
    for cx, cy, r, col in ((w * 0.85, h * 0.1, w * 0.5, style.ACCENT), (w * 0.05, h * 0.95, w * 0.45, style.ACCENT_2)):
        rg = QRadialGradient(QPointF(cx, cy), r)
        c = QColor(col); c.setAlpha(55)
        rg.setColorAt(0, c)
        c2 = QColor(col); c2.setAlpha(0)
        rg.setColorAt(1, c2)
        p.fillRect(0, 0, w, h, rg)


# ---------- banner ----------
W, H = 1600, 860
banner = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
p = QPainter(banner)
p.setRenderHint(QPainter.Antialiasing)
p.setRenderHint(QPainter.SmoothPixmapTransform)
background(p, W, H)

p.drawPixmap(90, 120, style.app_icon_pixmap(180).scaled(96, 96, Qt.KeepAspectRatio, Qt.SmoothTransformation))
p.setPen(QColor("white"))
p.setFont(QFont("Segoe UI", 54, QFont.Bold))
p.drawText(QPointF(90, 300), "Susurro")
p.setFont(QFont("Segoe UI", 21))
p.setPen(QColor("#c9cbe0"))
for i, line in enumerate(("Hablá. Soltá. Listo.", "Dictado por voz 100 % local", "para Windows, macOS y Linux.")):
    p.drawText(QPointF(92, 365 + i * 40), line)
x = 92
for i, k in enumerate(("Ctrl", "Espacio")):
    x += keycap(p, x, 510, k, True) + 12
    if i == 0:
        p.setPen(QColor(style.MUTED)); p.setFont(QFont("Segoe UI", 18))
        p.drawText(QPointF(x, 542), "+"); x += 26
p.setFont(QFont("Segoe UI", 15))
p.setPen(QColor(style.MUTED))
p.drawText(QPointF(92, 620), "Sin nube · Sin cuentas · Modelos Whisper en tu PC")

shot = shots["dictado"].scaledToWidth(860, Qt.SmoothTransformation)
sx, sy = W - shot.width() - 80, (H - shot.height()) // 2
for i in range(24, 0, -3):  # sombra
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(0, 0, 0, 10))
    p.drawRoundedRect(QRectF(sx - i, sy - i + 14, shot.width() + 2 * i, shot.height() + 2 * i), 18 + i, 18 + i)
p.drawImage(sx, sy, rounded(shot, 14))
pen = QPen(QColor(255, 255, 255, 30)); p.setPen(pen); p.setBrush(Qt.NoBrush)
p.drawRoundedRect(QRectF(sx, sy, shot.width(), shot.height()), 14, 14)

levels = iter([0.35, 0.6, 0.8, 0.5, 0.9, 0.7, 0.4, 0.65, 0.85, 0.55, 0.75, 0.45, 0.6, 0.95, 0.7, 0.5, 0.8, 0.6, 0.4, 0.7, 0.85, 0.65])
ov = Overlay(lambda: 0.0)
ov._levels.extend(list(levels))
ov._state = "rec"
draw_overlay(p, ov, sx + shot.width() // 2 - ov.W // 2, sy + shot.height() - 30)
p.end()
banner.save(str(OUT / "banner.png"))

# ---------- GIF de demostración ----------
GW, GH = 960, 540
TEXT = "Mañana a las diez tengo reunión con el equipo de diseño. ¿Alguien puede traer las muestras?"
frames = []
random.seed(4)
ov = Overlay(lambda: 0.0)
TOTAL = 96


def editor(p: QPainter, typed: str, caret: bool, flash: float) -> QRectF:
    r = QRectF(80, 50, GW - 160, 310)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(0, 0, 0, 90))
    p.drawRoundedRect(r.adjusted(-4, 6, 4, 10), 16, 16)
    p.setBrush(QColor("#f6f6f9"))
    p.drawRoundedRect(r, 14, 14)
    p.setBrush(QColor("#e7e7ee"))
    path = QPainterPath(); path.addRoundedRect(QRectF(r.x(), r.y(), r.width(), 42), 14, 14)
    p.drawPath(path)
    p.drawRect(QRectF(r.x(), r.y() + 28, r.width(), 14))
    for i, c in enumerate(("#ff5f57", "#febc2e", "#28c840")):
        p.setBrush(QColor(c)); p.drawEllipse(QPointF(r.x() + 22 + i * 20, r.y() + 21), 6, 6)
    p.setPen(QColor("#555")); p.setFont(QFont("Segoe UI", 11, QFont.DemiBold))
    p.drawText(QRectF(r.x(), r.y(), r.width(), 42), Qt.AlignCenter, "Notas — Reunión.txt")
    p.setPen(QColor("#2a2a33")); p.setFont(QFont("Segoe UI", 17))
    tr = QRectF(r.x() + 32, r.y() + 66, r.width() - 64, r.height() - 90)
    p.drawText(tr.adjusted(0, 0, 0, -0), Qt.TextWordWrap, "Pendientes de hoy:\n")
    body = tr.adjusted(0, 42, 0, 0)
    if flash > 0:
        hl = QColor(style.ACCENT); hl.setAlphaF(0.18 * flash)
        br = p.boundingRect(body, Qt.TextWordWrap, typed + " ")
        p.fillRect(br.adjusted(-6, -3, 6, 3), hl)
    p.setPen(QColor("#2a2a33"))
    p.drawText(body, Qt.TextWordWrap, typed)
    if caret:
        fm = p.fontMetrics()
        br = p.boundingRect(body, Qt.TextWordWrap, typed or " ")
        lines = max(1, round(br.height() / fm.height()))
        cx = body.x() + (fm.horizontalAdvance(_last_line(typed, body.width(), fm)) if typed else 0) + 2
        cy = body.y() + (lines - 1) * fm.height()
        p.setPen(QPen(QColor(style.ACCENT), 2))
        p.drawLine(QPointF(cx, cy + 3), QPointF(cx, cy + fm.height() - 3))
    return r


def _last_line(text: str, width: float, fm) -> str:
    line = ""
    for word in text.split(" "):
        cand = (line + " " + word).strip()
        if fm.horizontalAdvance(cand) > width and line:
            line = word
        else:
            line = cand
    return line


for f in range(TOTAL):
    img = QImage(GW, GH, QImage.Format_RGB32)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    background(p, GW, GH)
    rec = 12 <= f < 50
    busy = 50 <= f < 60
    done = f >= 60
    typed = TEXT if done else ""
    flash = max(0.0, 1 - (f - 60) / 14) if done else 0.0
    editor(p, typed, caret=(f // 6) % 2 == 0 or rec or busy, flash=flash)

    # teclas
    x = GW / 2 - 140
    pressed = rec
    w1 = keycap(p, x, 446, "Ctrl", pressed)
    p.setPen(QColor(style.MUTED)); p.setFont(QFont("Segoe UI", 16))
    p.drawText(QPointF(x + w1 + 12, 476), "+")
    keycap(p, x + w1 + 38, 446, "Espacio", pressed)
    p.setFont(QFont("Segoe UI", 12)); p.setPen(QColor("#c9cbe0"))
    cap = ("Mantené el atajo en cualquier app…" if f < 12 else
           "…hablá…" if rec else "…soltá: se transcribe en tu PC" if busy else "Listo: el texto aparece donde está el cursor")
    p.drawText(QRectF(0, 504, GW, 30), Qt.AlignCenter, cap)

    if rec or busy:
        ov._state = "rec" if rec else "busy"
        ov._phase += 0.35
        if rec:
            t = (f - 12) / 6.0
            ov._levels.append(max(0.05, min(1, 0.45 + 0.35 * math.sin(t * 2.3) * random.random() + 0.25 * random.random())))
        else:
            ov._levels.append(0)
        draw_overlay(p, ov, GW // 2 - ov.W // 2, 378)
    p.end()
    frames.append(img)


def to_pil(q: QImage) -> Image.Image:
    q = q.convertToFormat(QImage.Format_RGBA8888)
    return Image.frombuffer("RGBA", (q.width(), q.height()), bytes(q.constBits()), "raw", "RGBA", 0, 1).convert("RGB")


pil = [to_pil(fr) for fr in frames]
durations = [70] * len(pil)
durations[-1] = 2200
# paleta común: 200 colores de muestra + los colores de marca exactos (si no, se pierden)
sample = Image.new("RGB", (GW, GH * 4))
for i, k in enumerate((0, 30, 55, TOTAL - 1)):
    sample.paste(pil[k], (0, GH * i))
base = sample.quantize(colors=200, method=Image.Quantize.MEDIANCUT).getpalette()[:200 * 3]
brand = [style.DANGER, style.ACCENT, style.ACCENT_2, style.OK, "#ff5f57", "#febc2e", "#28c840", "#ffffff"]
for hexc in brand:
    c = QColor(hexc)
    for a in (1.0, 0.8, 0.6, 0.45):  # tonos sobre fondo oscuro
        base += [int(c.red() * a + 18 * (1 - a)), int(c.green() * a + 19 * (1 - a)), int(c.blue() * a + 25 * (1 - a))]
base += [0, 0, 0] * (256 - len(base) // 3)
pal = Image.new("P", (1, 1))
pal.putpalette(base)
q = [im.quantize(palette=pal, dither=Image.Dither.NONE) for im in pil]
q[0].save(OUT / "demo.gif", save_all=True, append_images=q[1:], duration=durations, loop=0, optimize=False, disposal=1)
print("listo:", sorted(x.name for x in OUT.iterdir()))

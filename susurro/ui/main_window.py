"""Ventana principal: Inicio, Modelos, Atajo y Ajustes."""
from __future__ import annotations

import math
from typing import TYPE_CHECKING

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QGuiApplication, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import (QAbstractButton, QButtonGroup, QCheckBox, QComboBox, QFileDialog,
                               QFrame, QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMessageBox,
                               QProgressBar, QPushButton, QRadioButton, QScrollArea, QSizePolicy,
                               QStackedWidget, QVBoxLayout, QWidget)

from .. import models
from ..audio import input_devices
from ..config import APP_NAME, VERSION
from . import style

if TYPE_CHECKING:
    from ..app import Controller


# ---------- piezas reutilizables ----------

def label(text: str = "", obj: str | None = None, wrap: bool = False) -> QLabel:
    lb = QLabel(text)
    if obj:
        lb.setObjectName(obj)
    lb.setWordWrap(wrap)
    return lb


def card() -> QFrame:
    f = QFrame()
    f.setObjectName("card")
    return f


def vbox(parent=None, margins=(0, 0, 0, 0), spacing=10) -> QVBoxLayout:
    lay = QVBoxLayout(parent)
    lay.setContentsMargins(*margins)
    lay.setSpacing(spacing)
    return lay


def hbox(parent=None, margins=(0, 0, 0, 0), spacing=10) -> QHBoxLayout:
    lay = QHBoxLayout(parent)
    lay.setContentsMargins(*margins)
    lay.setSpacing(spacing)
    return lay


def keycaps(text: str) -> QWidget:
    w = QWidget()
    lay = hbox(w, spacing=8)
    parts = [p.strip() for p in text.split("+")]
    for i, part in enumerate(parts):
        k = label(part, "keycap")
        lay.addWidget(k)
        if i < len(parts) - 1:
            lay.addWidget(label("+", "muted"))
    lay.addStretch()
    return w


def page_header(title: str, sub: str) -> QWidget:
    w = QWidget()
    lay = vbox(w, spacing=4)
    lay.addWidget(label(title, "pageTitle"))
    lay.addWidget(label(sub, "pageSub", wrap=True))
    return w


def scroll_page(inner: QWidget) -> QScrollArea:
    sa = QScrollArea()
    sa.setWidgetResizable(True)
    sa.setFrameShape(QFrame.NoFrame)
    sa.setWidget(inner)
    return sa


class Dots(QWidget):
    """Barra de 5 puntos para velocidad/precisión."""

    def __init__(self, value: int, color: str) -> None:
        super().__init__()
        self.value, self.color = value, color
        self.setFixedSize(5 * 12, 10)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        for i in range(5):
            p.setBrush(QColor(self.color) if i < self.value else QColor(style.BORDER))
            p.drawRoundedRect(QRectF(i * 12, 2, 9, 6), 3, 3)
        p.end()


class MicButton(QAbstractButton):
    """Botón circular grande con halo animado según el nivel de audio."""

    def __init__(self, level_source) -> None:
        super().__init__()
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(176, 176)
        self._level = level_source
        self.state = "idle"  # idle | rec | busy | off
        self._phase = 0.0
        self._smooth = 0.0
        self._t = QTimer(self, interval=30, timeout=self._tick)
        self._t.start()

    def set_state(self, s: str) -> None:
        self.state = s
        self.update()

    def _tick(self) -> None:
        self._phase += 0.08
        target = self._level() if self.state == "rec" else 0.0
        self._smooth += (target - self._smooth) * 0.3
        if self.state in ("rec", "busy") or self._smooth > 0.01:
            self.update()

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = QPointF(self.width() / 2, self.height() / 2)
        base_r = 54
        if self.state == "rec":
            col, col2 = QColor(style.DANGER), QColor("#ff8aa0")
        elif self.state == "off":
            col, col2 = QColor("#3a3f4c"), QColor("#4a5060")
        else:
            col, col2 = QColor(style.ACCENT), QColor(style.ACCENT_2)

        # halo
        halo = base_r + 10 + self._smooth * 26 + (4 * math.sin(self._phase) if self.state == "busy" else 0)
        g = QRadialGradient(c, halo + 14)
        hc = QColor(col); hc.setAlpha(90 if self.state != "off" else 20)
        g.setColorAt(0.55, hc)
        hc2 = QColor(col); hc2.setAlpha(0)
        g.setColorAt(1.0, hc2)
        p.setPen(Qt.NoPen)
        p.setBrush(g)
        p.drawEllipse(c, halo + 14, halo + 14)

        # anillo de progreso al transcribir
        if self.state == "busy":
            pen = QPen(QColor(style.ACCENT_2), 4)
            pen.setCapStyle(Qt.RoundCap)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            start = int(-self._phase * 180 / math.pi * 16 * 1.6) % (360 * 16)
            p.drawArc(QRectF(c.x() - base_r - 9, c.y() - base_r - 9, (base_r + 9) * 2, (base_r + 9) * 2), start, 100 * 16)

        # círculo
        g2 = QRadialGradient(QPointF(c.x() - 18, c.y() - 22), base_r * 1.6)
        g2.setColorAt(0, col2)
        g2.setColorAt(1, col)
        p.setPen(Qt.NoPen)
        p.setBrush(g2)
        hover = self.underMouse() and self.state != "off"
        r = base_r + (3 if hover else 0)
        p.drawEllipse(c, r, r)

        # glifo micrófono / stop
        p.setBrush(QColor("white"))
        if self.state == "rec":
            p.drawRoundedRect(QRectF(c.x() - 15, c.y() - 15, 30, 30), 6, 6)
        else:
            p.drawRoundedRect(QRectF(c.x() - 9, c.y() - 26, 18, 32), 9, 9)
            pen = QPen(QColor("white"), 4)
            pen.setCapStyle(Qt.RoundCap)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawArc(QRectF(c.x() - 17, c.y() - 16, 34, 32), 200 * 16, 140 * 16)
            p.drawLine(QPointF(c.x(), c.y() + 16), QPointF(c.x(), c.y() + 24))
            p.drawLine(QPointF(c.x() - 9, c.y() + 25), QPointF(c.x() + 9, c.y() + 25))
        p.end()


# ---------- páginas ----------

class HomePage(QWidget):
    def __init__(self, ctl: "Controller") -> None:
        super().__init__()
        self.ctl = ctl
        root = vbox(self, (32, 28, 32, 24), 18)

        top = hbox()
        top.addWidget(page_header("Dictado", "Hablá y el texto aparece donde esté el cursor."), 1)
        self.status = label("…", "statusPill")
        top.addWidget(self.status, 0, Qt.AlignTop)
        root.addLayout(top)

        hero = card()
        hl = vbox(hero, (24, 26, 24, 22), 12)
        self.mic = MicButton(lambda: ctl.recorder.level)
        self.mic.clicked.connect(ctl.toggle_from_ui)
        hl.addWidget(self.mic, 0, Qt.AlignHCenter)
        self.hint = label("", "muted")
        self.hint.setAlignment(Qt.AlignCenter)
        hl.addWidget(self.hint)
        self.caps_holder = vbox(spacing=0)
        hl.addLayout(self.caps_holder)
        root.addWidget(hero)

        hist_head = hbox()
        hist_head.addWidget(label("Historial", "h2"))
        hist_head.addStretch()
        clr = QPushButton("Borrar historial")
        clr.setObjectName("ghost")
        clr.clicked.connect(self._clear)
        hist_head.addWidget(clr)
        root.addLayout(hist_head)

        self.hist_box = QWidget()
        self.hist_lay = vbox(self.hist_box, spacing=8)
        root.addWidget(scroll_page(self.hist_box), 1)

        self.refresh_hotkey()
        self.refresh_history()

    def refresh_hotkey(self) -> None:
        while self.caps_holder.count():
            it = self.caps_holder.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        caps = keycaps(self.ctl.settings.hotkey.label)
        wrap = QWidget()
        wl = hbox(wrap)
        wl.addStretch(); wl.addWidget(caps); wl.addStretch()
        caps.layout().takeAt(caps.layout().count() - 1)  # quitar stretch final
        self.caps_holder.addWidget(wrap)
        verb = "Mantené" if self.ctl.settings.mode == "hold" else "Presioná"
        tail = "para dictar en cualquier app" if self.ctl.settings.mode == "hold" else "para empezar y otra vez para terminar"
        self.hint.setText(f"{verb} el atajo {tail} · o tocá el micrófono")

    def set_status(self, state: str, msg: str) -> None:
        colors = {"ready": style.OK, "loading": style.ACCENT, "busy": style.ACCENT_2,
                  "rec": style.DANGER, "error": style.DANGER, "none": style.MUTED}
        self.status.setText(f"●  {msg}")
        self.status.setStyleSheet(f"color: {colors.get(state, style.MUTED)};")
        self.status.setToolTip(msg)
        if len(msg) > 48:
            self.status.setText(f"●  {msg[:46]}…")
        mic_state = {"rec": "rec", "busy": "busy", "loading": "off", "none": "off", "error": "idle"}.get(state, "idle")
        if state == "error" and not self.ctl.engine.ready:
            mic_state = "off"
        self.mic.set_state(mic_state)

    def refresh_history(self) -> None:
        while self.hist_lay.count():
            it = self.hist_lay.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        items = self.ctl.history.items[:40]
        if not items:
            empty = label("Todavía no dictaste nada. Probá ahora: lo que digas aparece acá y en la app activa.", "muted", wrap=True)
            empty.setAlignment(Qt.AlignCenter)
            empty.setContentsMargins(0, 24, 0, 0)
            self.hist_lay.addWidget(empty)
        for it in items:
            c = card()
            cl = hbox(c, (16, 12, 10, 12), 12)
            col = vbox(spacing=4)
            t = label(it["text"] or "(sin voz detectada)", wrap=True)
            t.setTextInteractionFlags(Qt.TextSelectableByMouse)
            col.addWidget(t)
            col.addWidget(label(f'{it["ts"]} · {it["seconds"]} s de audio', "small"))
            cl.addLayout(col, 1)
            cp = QPushButton("Copiar")
            cp.setObjectName("ghost")
            cp.setCursor(Qt.PointingHandCursor)
            cp.clicked.connect(lambda _=False, txt=it["text"], b=cp: self._copy(txt, b))
            cl.addWidget(cp, 0, Qt.AlignTop)
            self.hist_lay.addWidget(c)
        self.hist_lay.addStretch()

    def _copy(self, txt: str, btn: QPushButton) -> None:
        QGuiApplication.clipboard().setText(txt)
        btn.setText("¡Copiado!")
        QTimer.singleShot(1200, lambda: btn.setText("Copiar"))

    def _clear(self) -> None:
        self.ctl.history.clear()
        self.refresh_history()


class ModelCard(QFrame):
    def __init__(self, page: "ModelsPage", info: models.ModelInfo) -> None:
        super().__init__()
        self.page, self.info = page, info
        lay = hbox(self, (18, 16, 18, 16), 16)
        left = vbox(spacing=6)
        title = hbox(spacing=8)
        title.addWidget(label(info.name, "h2"))
        if info.recommended:
            title.addWidget(label("RECOMENDADO", "badge"))
        if info.english_only:
            title.addWidget(label("SOLO INGLÉS", "badgeWarn"))
        title.addStretch()
        left.addLayout(title)
        left.addWidget(label(info.blurb, "muted", wrap=True))
        meta = hbox(spacing=18)
        size = f"{info.size_mb / 1000:.1f} GB" if info.size_mb >= 1000 else f"{info.size_mb} MB"
        meta.addWidget(label(f"Tamaño  {size}", "small"))
        for name, val, colr in (("Velocidad", info.speed, style.ACCENT_2), ("Precisión", info.accuracy, style.ACCENT)):
            m = hbox(spacing=6)
            m.addWidget(label(name, "small"))
            m.addWidget(Dots(val, colr))
            meta.addLayout(m)
        meta.addStretch()
        left.addLayout(meta)
        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        self.bar.setFixedHeight(6)
        self.bar.hide()
        left.addWidget(self.bar)
        self.bar_lbl = label("", "small")
        self.bar_lbl.hide()
        left.addWidget(self.bar_lbl)
        lay.addLayout(left, 1)

        right = vbox(spacing=6)
        self.main_btn = QPushButton()
        self.main_btn.setMinimumWidth(130)
        self.main_btn.setCursor(Qt.PointingHandCursor)
        self.main_btn.clicked.connect(self._main)
        right.addWidget(self.main_btn)
        self.del_btn = QPushButton("Eliminar")
        self.del_btn.setObjectName("ghost")
        self.del_btn.clicked.connect(self._delete)
        right.addWidget(self.del_btn, 0, Qt.AlignRight)
        right.addStretch()
        lay.addLayout(right)
        self.refresh()

    def refresh(self) -> None:
        ctl = self.page.ctl
        downloading = self.info.id in ctl.downloads
        have = models.is_downloaded(self.info.id)
        active = ctl.settings.model == self.info.id
        self.setObjectName("cardActive" if active else "card")
        self.style().unpolish(self); self.style().polish(self)
        self.bar.setVisible(downloading)
        self.bar_lbl.setVisible(downloading)
        self.del_btn.setVisible(have and not active and not downloading)
        if downloading:
            self.main_btn.setText("Descargando…")
            self.main_btn.setEnabled(False)
            self.main_btn.setObjectName("")
        elif active and have:
            self.main_btn.setText("✓  En uso")
            self.main_btn.setEnabled(False)
            self.main_btn.setObjectName("")
        elif have:
            self.main_btn.setText("Usar este")
            self.main_btn.setEnabled(True)
            self.main_btn.setObjectName("primary")
        else:
            self.main_btn.setText("Descargar")
            self.main_btn.setEnabled(True)
            self.main_btn.setObjectName("primary" if self.info.recommended else "")
        self.main_btn.style().unpolish(self.main_btn); self.main_btn.style().polish(self.main_btn)

    def set_progress(self, done: int) -> None:
        total = self.info.size_mb * 1_000_000
        frac = min(0.99, done / total) if total else 0
        self.bar.setValue(int(frac * 1000))
        self.bar_lbl.setText(f"{done / 1e6:,.0f} MB de ~{self.info.size_mb:,} MB".replace(",", "."))

    def _main(self) -> None:
        if models.is_downloaded(self.info.id):
            self.page.ctl.select_model(self.info.id)
        else:
            self.page.ctl.download_model(self.info.id)

    def _delete(self) -> None:
        r = QMessageBox.question(self, "Eliminar modelo",
                                 f"¿Borrar {self.info.name} del disco? Podés volver a descargarlo cuando quieras.")
        if r == QMessageBox.Yes:
            models.delete(self.info.id)
            self.page.refresh()


class ModelsPage(QWidget):
    def __init__(self, ctl: "Controller") -> None:
        super().__init__()
        self.ctl = ctl
        inner = QWidget()
        root = vbox(inner, (32, 28, 32, 28), 14)
        gpu = "Se detectó una GPU NVIDIA: los modelos grandes van a andar rápido." if models.cuda_available() \
            else "Sin GPU compatible: se usa la CPU. Small es el punto justo."
        root.addWidget(page_header("Modelos", "Todo corre en tu computadora: nada de audio sale a internet. " + gpu))
        self.cards: dict[str, ModelCard] = {}
        for info in models.CATALOG:
            c = ModelCard(self, info)
            self.cards[info.id] = c
            root.addWidget(c)

        custom = card()
        cl = hbox(custom, (18, 16, 18, 16), 16)
        col = vbox(spacing=4)
        col.addWidget(label("Modelo propio", "h2"))
        self.custom_lbl = label("", "muted", wrap=True)
        col.addWidget(self.custom_lbl)
        cl.addLayout(col, 1)
        b = QPushButton("Elegir carpeta…")
        b.clicked.connect(self._pick_custom)
        cl.addWidget(b, 0, Qt.AlignTop)
        self.custom_card = custom
        root.addWidget(custom)
        root.addStretch()
        lay = vbox(self)
        lay.addWidget(scroll_page(inner))

        self._poll = QTimer(self, interval=400, timeout=self._poll_progress)
        self._poll.start()
        self.refresh()

    def refresh(self) -> None:
        for c in self.cards.values():
            c.refresh()
        s = self.ctl.settings
        if s.model == "custom" and s.custom_model_path:
            self.custom_lbl.setText(f"En uso: {s.custom_model_path}")
            self.custom_card.setObjectName("cardActive")
        else:
            self.custom_lbl.setText("Cualquier modelo Whisper en formato CTranslate2 (faster-whisper), "
                                    "por ejemplo uno afinado para tu idioma.")
            self.custom_card.setObjectName("card")
        self.custom_card.style().unpolish(self.custom_card); self.custom_card.style().polish(self.custom_card)

    def _poll_progress(self) -> None:
        for mid in list(self.ctl.downloads):
            self.cards[mid].set_progress(models.dir_size(models.model_dir(mid)))

    def _pick_custom(self) -> None:
        d = QFileDialog.getExistingDirectory(self, "Carpeta del modelo (con model.bin y config.json)")
        if not d:
            return
        if not models.is_valid_model_dir(d):
            QMessageBox.warning(self, "Modelo no válido",
                                "Esa carpeta no tiene model.bin y config.json.\n"
                                "Tiene que ser un modelo convertido para faster-whisper (CTranslate2).")
            return
        self.ctl.select_custom(d)


class HotkeyPage(QWidget):
    def __init__(self, ctl: "Controller") -> None:
        super().__init__()
        self.ctl = ctl
        root = vbox(self, (32, 28, 32, 28), 16)
        root.addWidget(page_header("Atajo", "Funciona en todo el sistema, aunque la ventana esté cerrada."))

        c = card()
        cl = vbox(c, (22, 20, 22, 22), 14)
        cl.addWidget(label("Combinación actual", "small"))
        self.caps_slot = vbox(spacing=0)
        cl.addLayout(self.caps_slot)
        row = hbox()
        self.change = QPushButton("Cambiar atajo")
        self.change.setObjectName("primary")
        self.change.setCursor(Qt.PointingHandCursor)
        self.change.clicked.connect(self._capture)
        row.addWidget(self.change)
        reset = QPushButton("Restablecer (Ctrl + Espacio)")
        reset.clicked.connect(lambda: ctl.set_hotkey(["ctrl", "space"], "Ctrl + Espacio"))
        row.addWidget(reset)
        row.addStretch()
        cl.addLayout(row)
        self.capture_lbl = label("", "muted")
        cl.addWidget(self.capture_lbl)
        root.addWidget(c)

        m = card()
        ml = vbox(m, (22, 20, 22, 22), 12)
        ml.addWidget(label("Modo", "h2"))
        self.hold = QRadioButton("Mantener para hablar  —  grabás mientras tenés el atajo apretado")
        self.toggle = QRadioButton("Presionar para alternar  —  una vez empieza, otra vez termina")
        grp = QButtonGroup(self)
        grp.addButton(self.hold); grp.addButton(self.toggle)
        (self.hold if ctl.settings.mode == "hold" else self.toggle).setChecked(True)
        self.hold.toggled.connect(lambda on: ctl.set_setting("mode", "hold" if on else "toggle"))
        ml.addWidget(self.hold)
        ml.addWidget(self.toggle)
        root.addWidget(m)

        tip = label("Consejo: elegí una combinación que no uses en otras apps. "
                    "En macOS hay que dar permiso de Accesibilidad y Monitoreo de entrada.", "small", wrap=True)
        root.addWidget(tip)
        root.addStretch()
        ctl.hotkeys.captured.connect(self._captured)
        self.refresh()

    def refresh(self) -> None:
        while self.caps_slot.count():
            it = self.caps_slot.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        self.caps_slot.addWidget(keycaps(self.ctl.settings.hotkey.label))

    def _capture(self) -> None:
        self.change.setEnabled(False)
        self.change.setText("Esperando…")
        self.capture_lbl.setText("Presioná la nueva combinación y soltala. (Esc solo = cancelar)")
        self.ctl.hotkeys.begin_capture()

    def _captured(self, tokens: list, lbl: str) -> None:
        self.change.setEnabled(True)
        self.change.setText("Cambiar atajo")
        if tokens == ["esc"]:
            self.capture_lbl.setText("Cancelado.")
            self.ctl.hotkeys.set_tokens(self.ctl.settings.hotkey.tokens)
            return
        self.ctl.set_hotkey(tokens, lbl)
        self.capture_lbl.setText(f"Listo: {lbl}")


class SettingsPage(QWidget):
    def __init__(self, ctl: "Controller") -> None:
        super().__init__()
        self.ctl = ctl
        s = ctl.settings
        inner = QWidget()
        root = vbox(inner, (32, 28, 32, 28), 14)
        root.addWidget(page_header("Ajustes", "Se guardan solos."))

        def row(title: str, desc: str, widget: QWidget) -> QFrame:
            c = card()
            l = hbox(c, (18, 14, 18, 14), 16)
            col = vbox(spacing=2)
            col.addWidget(label(title, "h2"))
            if desc:
                col.addWidget(label(desc, "muted", wrap=True))
            l.addLayout(col, 1)
            widget.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
            l.addWidget(widget, 0, Qt.AlignVCenter)
            return c

        lang = QComboBox()
        for code, name in models.LANGUAGES:
            lang.addItem(name, code)
        lang.setCurrentIndex(max(0, lang.findData(s.language)))
        lang.setMinimumWidth(220)
        lang.currentIndexChanged.connect(lambda _: ctl.set_setting("language", lang.currentData()))
        root.addWidget(row("Idioma", "Fijarlo mejora la precisión y la velocidad.", lang))

        mic = QComboBox()
        mic.addItem("Predeterminado del sistema", None)
        for idx, name in input_devices():
            mic.addItem(name, idx)
        mic.setCurrentIndex(max(0, mic.findData(s.input_device)))
        mic.setMinimumWidth(260)
        mic.setMaximumWidth(320)
        mic.currentIndexChanged.connect(lambda _: ctl.set_setting("input_device", mic.currentData()))
        root.addWidget(row("Micrófono", "", mic))

        dev = QComboBox()
        for code, name in (("auto", "Automático"), ("cpu", "CPU"), ("cuda", "GPU NVIDIA (CUDA)")):
            dev.addItem(name, code)
        dev.setCurrentIndex(max(0, dev.findData(s.device)))
        dev.setMinimumWidth(220)
        dev.currentIndexChanged.connect(lambda _: ctl.set_setting("device", dev.currentData(), reload=True))
        root.addWidget(row("Procesador", "Automático usa la GPU si hay una compatible.", dev))

        prompt = QLineEdit(s.initial_prompt)
        prompt.setPlaceholderText("Ej.: Kubernetes, Mateo, Rosario, PySide…")
        prompt.setMinimumWidth(300)
        prompt.editingFinished.connect(lambda: ctl.set_setting("initial_prompt", prompt.text().strip()))
        root.addWidget(row("Vocabulario", "Nombres o palabras raras que querés que escriba bien.", prompt))

        def toggle(key: str, title: str, desc: str) -> None:
            cb = QCheckBox()
            cb.setChecked(bool(getattr(s, key)))
            cb.toggled.connect(lambda on: ctl.set_setting(key, on))
            root.addWidget(row(title, desc, cb))

        toggle("auto_paste", "Pegar automáticamente", "Escribe el texto en la app activa. Si lo apagás, solo se copia.")
        toggle("restore_clipboard", "Restaurar portapapeles", "Después de pegar, vuelve a dejar lo que tenías copiado.")
        toggle("trailing_space", "Espacio al final", "Para seguir dictando de corrido.")
        toggle("show_overlay", "Indicador flotante", "Muestra una píldora con la onda de tu voz mientras grabás.")
        toggle("sounds", "Sonidos", "Un clic suave al empezar y al terminar.")
        toggle("minimize_to_tray", "Seguir en segundo plano al cerrar", "La app queda en la bandeja del sistema.")
        toggle("start_hidden", "Iniciar oculta", "Arranca directo en la bandeja.")

        root.addWidget(label(f"{APP_NAME} {VERSION} · código abierto · MIT", "small"))
        root.addStretch()
        lay = vbox(self)
        lay.addWidget(scroll_page(inner))


# ---------- ventana ----------

class MainWindow(QMainWindow):
    closing = Signal()

    def __init__(self, ctl: "Controller") -> None:
        super().__init__()
        self.ctl = ctl
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(style.app_icon())
        self.resize(940, 680)
        self.setMinimumSize(780, 560)

        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        lay = hbox(root, spacing=0)

        side = QFrame()
        side.setObjectName("sidebar")
        side.setFixedWidth(210)
        sl = vbox(side, (16, 22, 16, 18), 4)
        brand = hbox(spacing=10)
        logo = QLabel()
        logo.setPixmap(style.app_icon_pixmap(64).scaled(34, 34, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        brand.addWidget(logo)
        bt = vbox(spacing=0)
        bt.addWidget(label(APP_NAME, "brand"))
        bt.addWidget(label("voz a texto local", "brandSub"))
        brand.addLayout(bt)
        brand.addStretch()
        sl.addLayout(brand)
        sl.addSpacing(22)

        self.stack = QStackedWidget()
        self.home = HomePage(ctl)
        self.models = ModelsPage(ctl)
        self.hotkey = HotkeyPage(ctl)
        self.settings = SettingsPage(ctl)
        self.nav_group = QButtonGroup(self)
        for i, (name, page) in enumerate((("  Dictado", self.home), ("  Modelos", self.models),
                                          ("  Atajo", self.hotkey), ("  Ajustes", self.settings))):
            self.stack.addWidget(page)
            b = QPushButton(name)
            b.setObjectName("nav")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, idx=i: self.stack.setCurrentIndex(idx))
            self.nav_group.addButton(b, i)
            sl.addWidget(b)
        self.nav_group.button(0).setChecked(True)
        sl.addStretch()
        self.model_lbl = label("", "small", wrap=True)
        sl.addWidget(self.model_lbl)
        lay.addWidget(side)
        lay.addWidget(self.stack, 1)
        self.refresh_model_label()

    def go_models(self) -> None:
        self.nav_group.button(1).setChecked(True)
        self.stack.setCurrentIndex(1)

    def refresh_model_label(self) -> None:
        s = self.ctl.settings
        name = "Propio" if s.model == "custom" else models.BY_ID.get(s.model, models.RECOMMENDED).name
        self.model_lbl.setText(f"Modelo: {name}")

    def closeEvent(self, e) -> None:
        if self.ctl.settings.minimize_to_tray and self.ctl.tray_available():
            e.ignore()
            self.hide()
            self.ctl.notify_hidden()
        else:
            self.closing.emit()
            e.accept()

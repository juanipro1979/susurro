"""Carga del modelo y transcripción en un hilo propio."""
from __future__ import annotations

import queue
import threading
import time

import numpy as np
from PySide6.QtCore import QObject, Signal

from . import models
from .audio import SAMPLE_RATE


class Engine(QObject):
    status = Signal(str, str)          # estado (loading|ready|busy|error|none), mensaje
    transcribed = Signal(str, float, float, bool)  # texto, seg. de audio, seg. de cómputo, pegar

    def __init__(self) -> None:
        super().__init__()
        self._model = None
        self._model_key = None
        self._jobs: queue.Queue = queue.Queue()
        self.ready = False
        threading.Thread(target=self._loop, daemon=True, name="engine").start()

    # ---- API pública (cualquier hilo) ----
    def load(self, path: str, device: str, key: str) -> None:
        self._jobs.put(("load", path, device, key))

    def transcribe(self, audio: np.ndarray, language: str, prompt: str, paste: bool) -> None:
        self._jobs.put(("transcribe", audio, language, prompt, paste))

    def unload(self) -> None:
        self._jobs.put(("unload",))

    # ---- hilo de trabajo ----
    def _loop(self) -> None:
        while True:
            job = self._jobs.get()
            try:
                if job[0] == "load":
                    self._do_load(*job[1:])
                elif job[0] == "transcribe":
                    self._do_transcribe(*job[1:])
                elif job[0] == "unload":
                    self._model, self._model_key, self.ready = None, None, False
                    self.status.emit("none", "Sin modelo")
            except Exception as e:  # nunca matar el hilo
                self.status.emit("error", str(e))

    def _do_load(self, path: str, device: str, key: str) -> None:
        if key == self._model_key and self._model is not None:
            self.ready = True
            self.status.emit("ready", "Listo")
            return
        from faster_whisper import WhisperModel

        self.ready = False
        self._model = None
        self.status.emit("loading", "Cargando modelo…")
        want_cuda = device == "cuda" or (device == "auto" and models.cuda_available())
        attempts = [("cuda", "float16"), ("cpu", "int8")] if want_cuda else [("cpu", "int8")]
        last_err = None
        for dev, ctype in attempts:
            try:
                m = WhisperModel(path, device=dev, compute_type=ctype)
                # calentamiento: primera inferencia más rápida para el usuario
                m.transcribe(np.zeros(SAMPLE_RATE // 2, np.float32), language="en", beam_size=1)
                self._model, self._model_key, self.ready = m, key, True
                self.status.emit("ready", f"Listo · {'GPU' if dev == 'cuda' else 'CPU'}")
                return
            except Exception as e:
                last_err = e
        self.status.emit("error", f"No se pudo cargar el modelo: {last_err}")

    def _do_transcribe(self, audio: np.ndarray, language: str, prompt: str, paste: bool) -> None:
        secs = len(audio) / SAMPLE_RATE
        if self._model is None:
            self.status.emit("error", "Primero descargá o elegí un modelo")
            return
        if secs < 0.3:
            self.status.emit("ready", "Listo")
            return
        self.status.emit("busy", "Transcribiendo…")
        t0 = time.perf_counter()
        segments, _info = self._model.transcribe(
            audio,
            language=None if language == "auto" else language,
            beam_size=5,
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 500},
            initial_prompt=prompt or None,
            condition_on_previous_text=False,
        )
        text = " ".join(s.text.strip() for s in segments).strip()
        dt = time.perf_counter() - t0
        self.status.emit("ready", "Listo")
        self.transcribed.emit(text, secs, dt, paste)

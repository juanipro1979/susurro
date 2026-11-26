"""Captura de micrófono a 16 kHz mono."""
from __future__ import annotations

import threading

import numpy as np
import sounddevice as sd

SAMPLE_RATE = 16_000


def input_devices() -> list[tuple[int, str]]:
    out = []
    try:
        for i, d in enumerate(sd.query_devices()):
            if d.get("max_input_channels", 0) > 0:
                out.append((i, d["name"]))
    except Exception:
        pass
    return out


class Recorder:
    def __init__(self) -> None:
        self._chunks: list[np.ndarray] = []
        self._lock = threading.Lock()
        self._stream: sd.InputStream | None = None
        self.level = 0.0  # 0..1, lo lee la UI

    @property
    def recording(self) -> bool:
        return self._stream is not None

    def start(self, device: int | None = None) -> None:
        if self._stream:
            return
        with self._lock:
            self._chunks = []
        self.level = 0.0
        try:
            self._stream = sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32",
                                          device=device, callback=self._cb, blocksize=800)
        except Exception:
            if device is None:
                raise
            # el dispositivo guardado ya no existe: usar el predeterminado
            self._stream = sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32",
                                          callback=self._cb, blocksize=800)
        self._stream.start()

    def _cb(self, indata, frames, time_info, status) -> None:
        mono = indata[:, 0].copy()
        with self._lock:
            self._chunks.append(mono)
        rms = float(np.sqrt(np.mean(mono ** 2)) + 1e-9)
        # escala logarítmica suave para el medidor
        self.level = max(0.0, min(1.0, (20 * np.log10(rms) + 55) / 45))

    def stop(self) -> np.ndarray:
        if self._stream:
            try:
                self._stream.stop()
                self._stream.close()
            finally:
                self._stream = None
        self.level = 0.0
        with self._lock:
            audio = np.concatenate(self._chunks) if self._chunks else np.zeros(0, np.float32)
            self._chunks = []
        return audio

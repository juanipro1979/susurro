"""Prueba de punta a punta sin micrófono: descarga un modelo y transcribe un WAV.

uso: python tools/selftest.py audio.wav [modelo]
"""
import sys
import time
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from susurro import models  # noqa: E402
from susurro.hotkey import make_label  # noqa: E402

wav_path = sys.argv[1]
model_id = sys.argv[2] if len(sys.argv) > 2 else "small"

assert make_label([("space", "Espacio"), ("ctrl", "Ctrl")]) == (["ctrl", "space"], "Ctrl + Espacio")

if not models.is_downloaded(model_id):
    t = time.time()
    models.download(model_id)
    print(f"descargado {model_id} en {time.time() - t:.0f}s ({models.dir_size(models.model_dir(model_id)) / 1e6:.0f} MB)")

with wave.open(wav_path) as w:
    sr, ch = w.getframerate(), w.getnchannels()
    pcm = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
if ch > 1:
    pcm = pcm.reshape(-1, ch).mean(1)
if sr != 16000:
    pcm = np.interp(np.linspace(0, len(pcm), int(len(pcm) * 16000 / sr), endpoint=False), np.arange(len(pcm)), pcm)
pcm = pcm.astype(np.float32)

from faster_whisper import WhisperModel  # noqa: E402

m = WhisperModel(str(models.model_dir(model_id)), device="cpu", compute_type="int8")
t = time.time()
segs, info = m.transcribe(pcm, language="es", beam_size=5, vad_filter=True)
text = " ".join(s.text.strip() for s in segs)
print(f"audio {len(pcm) / 16000:.1f}s -> {time.time() - t:.1f}s")
print("TEXTO:", text)

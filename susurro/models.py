"""Catálogo de modelos Whisper locales (formato CTranslate2 / faster-whisper)."""
from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path

from .config import MODELS_DIR

REQUIRED_FILES = ("model.bin", "config.json")
ALLOW_PATTERNS = ["config.json", "preprocessor_config.json", "model.bin",
                  "tokenizer.json", "vocabulary.*"]


@dataclass(frozen=True)
class ModelInfo:
    id: str
    name: str
    repo: str
    size_mb: int
    speed: int        # 1-5
    accuracy: int     # 1-5
    blurb: str
    recommended: bool = False
    english_only: bool = False


CATALOG: list[ModelInfo] = [
    ModelInfo("tiny", "Tiny", "Systran/faster-whisper-tiny", 75, 5, 1,
              "Ultraliviano. Para PCs muy modestas o pruebas."),
    ModelInfo("base", "Base", "Systran/faster-whisper-base", 145, 5, 2,
              "Muy rápido. Bien para frases cortas y claras."),
    ModelInfo("small", "Small", "Systran/faster-whisper-small", 484, 4, 4,
              "El mejor equilibrio: liviano, rápido y preciso en español.", recommended=True),
    ModelInfo("large-v3-turbo", "Large v3 Turbo", "mobiuslabsgmbh/faster-whisper-large-v3-turbo", 1620, 3, 5,
              "Casi la precisión de Large v3, mucho más rápido. Ideal con GPU."),
    ModelInfo("medium", "Medium", "Systran/faster-whisper-medium", 1530, 2, 4,
              "Más preciso que Small, bastante más lento en CPU."),
    ModelInfo("large-v3", "Large v3", "Systran/faster-whisper-large-v3", 3090, 1, 5,
              "Máxima precisión. Pesado: recomendado solo con GPU."),
    ModelInfo("distil-large-v3", "Distil Large v3", "Systran/faster-distil-whisper-large-v3", 1510, 4, 4,
              "Rapidísimo y preciso, pero solo en inglés.", english_only=True),
]
BY_ID = {m.id: m for m in CATALOG}
RECOMMENDED = next(m for m in CATALOG if m.recommended)


def model_dir(model_id: str) -> Path:
    return MODELS_DIR / model_id


def is_valid_model_dir(path: Path | str) -> bool:
    p = Path(path)
    return p.is_dir() and all((p / f).is_file() for f in REQUIRED_FILES)


def is_downloaded(model_id: str) -> bool:
    return is_valid_model_dir(model_dir(model_id))


def dir_size(path: Path) -> int:
    total = 0
    if path.exists():
        for f in path.rglob("*"):
            try:
                if f.is_file():
                    total += f.stat().st_size
            except OSError:
                pass
    return total


def download(model_id: str) -> Path:
    """Descarga bloqueante (usar desde un hilo)."""
    from huggingface_hub import snapshot_download

    info = BY_ID[model_id]
    target = model_dir(model_id)
    target.mkdir(parents=True, exist_ok=True)
    snapshot_download(info.repo, local_dir=str(target), allow_patterns=ALLOW_PATTERNS)
    shutil.rmtree(target / ".cache", ignore_errors=True)
    if not is_valid_model_dir(target):
        raise RuntimeError("La descarga terminó pero faltan archivos del modelo.")
    return target


def delete(model_id: str) -> None:
    shutil.rmtree(model_dir(model_id), ignore_errors=True)


def cuda_available() -> bool:
    try:
        import ctranslate2
        return ctranslate2.get_cuda_device_count() > 0
    except Exception:
        return False


LANGUAGES = [
    ("auto", "Detectar automáticamente"), ("es", "Español"), ("en", "Inglés"),
    ("pt", "Portugués"), ("fr", "Francés"), ("it", "Italiano"), ("de", "Alemán"),
    ("ca", "Catalán"), ("nl", "Neerlandés"), ("ja", "Japonés"), ("zh", "Chino"),
    ("ru", "Ruso"), ("ko", "Coreano"), ("ar", "Árabe"), ("hi", "Hindi"),
]

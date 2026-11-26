"""Persistent settings and app paths."""
from __future__ import annotations

import json
import sys
import threading
from dataclasses import asdict, dataclass, field
from pathlib import Path

from platformdirs import user_config_dir, user_data_dir

APP_NAME = "Susurro"
APP_ID = "susurro"
VERSION = "1.0.0"

CONFIG_DIR = Path(user_config_dir(APP_ID, appauthor=False))
DATA_DIR = Path(user_data_dir(APP_ID, appauthor=False))
MODELS_DIR = DATA_DIR / "models"
CONFIG_FILE = CONFIG_DIR / "settings.json"
HISTORY_FILE = DATA_DIR / "history.json"

for _d in (CONFIG_DIR, DATA_DIR, MODELS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

IS_MAC = sys.platform == "darwin"
IS_WIN = sys.platform.startswith("win")


@dataclass
class Hotkey:
    tokens: list[str] = field(default_factory=lambda: ["ctrl", "space"])
    label: str = "Ctrl + Espacio"


@dataclass
class Settings:
    hotkey: Hotkey = field(default_factory=Hotkey)
    mode: str = "hold"              # "hold" (mantener) | "toggle" (presionar para iniciar/detener)
    model: str = "small"            # id del catálogo o "custom"
    custom_model_path: str = ""
    language: str = "es"            # "auto" falla seguido con frases cortas
    device: str = "auto"            # auto | cpu | cuda
    input_device: int | None = None # None = micrófono predeterminado
    auto_paste: bool = True
    restore_clipboard: bool = True
    trailing_space: bool = True
    sounds: bool = True
    show_overlay: bool = True
    minimize_to_tray: bool = True
    start_hidden: bool = False
    initial_prompt: str = ""

    @classmethod
    def load(cls) -> "Settings":
        s = cls()
        try:
            raw = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return s
        for k, v in raw.items():
            if k == "hotkey" and isinstance(v, dict):
                s.hotkey = Hotkey(tokens=list(v.get("tokens") or s.hotkey.tokens),
                                  label=v.get("label") or s.hotkey.label)
            elif hasattr(s, k):
                setattr(s, k, v)
        return s

    def save(self) -> None:
        tmp = CONFIG_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(asdict(self), indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(CONFIG_FILE)


class History:
    """Últimas transcripciones (máx. 100)."""

    MAX = 100

    def __init__(self) -> None:
        self._lock = threading.Lock()
        try:
            self.items: list[dict] = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.items = []

    def add(self, text: str, seconds: float, ts: str) -> dict:
        item = {"text": text, "seconds": round(seconds, 1), "ts": ts}
        with self._lock:
            self.items.insert(0, item)
            del self.items[self.MAX:]
            self._save()
        return item

    def clear(self) -> None:
        with self._lock:
            self.items = []
            self._save()

    def _save(self) -> None:
        HISTORY_FILE.write_text(json.dumps(self.items, ensure_ascii=False, indent=1), encoding="utf-8")

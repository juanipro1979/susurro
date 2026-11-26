"""Genera assets/icon.png, icon.ico e icon.icns a partir del icono dibujado en la app."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PIL import Image  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402

from susurro.ui.style import app_icon_pixmap  # noqa: E402

app = QGuiApplication(["x", "-platform", "offscreen"])
out = ROOT / "assets"
out.mkdir(exist_ok=True)
app_icon_pixmap(1024).save(str(out / "icon.png"))
img = Image.open(out / "icon.png")
img.save(out / "icon.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
img.save(out / "icon.icns")
print("iconos en", out)

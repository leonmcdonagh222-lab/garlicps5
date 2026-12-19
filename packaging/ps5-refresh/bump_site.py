"""Bump the website and installer script to Save Garage 1.67.1."""
from pathlib import Path
R = Path(__file__).resolve().parents[2]
for rel in ("docs/index.html", "packaging/save-garage/windows-installer.nsi"):
    p = R / rel
    t = p.read_text(encoding="utf-8")
    t = t.replace("save-garage-custom-1.67.0", "save-garage-custom-1.67.1").replace("1.67.0", "1.67.1")
    p.write_text(t, encoding="utf-8")
print("BUMPED_SITE")

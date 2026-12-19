# PyInstaller spec for GarlicPS5 desktop.
# Build on each target OS:
#   pyinstaller packaging/garlicps5.spec --noconfirm

import importlib.util
import os
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_all

ROOT = Path(SPECPATH).parent  # noqa: F821 - SPECPATH is set by PyInstaller

datas = [
    (str(ROOT / "templates"), "templates"),
    (str(ROOT / "static"), "static"),
    (str(ROOT / "data"), "data"),
]
if (ROOT / "titles.db").exists():
    datas.append((str(ROOT / "titles.db"), "."))

binaries = []
hiddenimports = [
    "app",
    "auth",
    "models",
    "config",
    "hypercorn.asyncio",
    "hypercorn.config",
    "quart",
    "aiosqlite",
    "bcrypt",
    "anycrc",
    "crc32c",
    "lz4",
    "mmh3",
    "orjson",
    "PIL",
    "pyaes",
    "Crypto",
    "dateutil",
    "zstandard",
    "httpx",
]

# pywebview loads its platform backend at runtime, so collect it explicitly.
# Linux does not use pywebview (it uses a Chromium app window or default browser).
if not sys.platform.startswith("linux") and importlib.util.find_spec("webview") is not None:
    pkg_datas, pkg_binaries, pkg_hidden = collect_all("webview")
    datas += pkg_datas
    binaries += pkg_binaries
    hiddenimports += pkg_hidden

a = Analysis(
    [str(ROOT / "desktop.py")],
    pathex=[str(ROOT)],
    binaries=binaries,
    datas=datas,
    hiddenimports=sorted(set(hiddenimports)),
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter",
        "gi",
        "PyQt5",
        "PyQt6",
        "QtPy",
        "PySide6",
        "matplotlib",
        "numpy",
        "pytest",
        "ruff",
    ],
    noarchive=False,
)

pyz = PYZ(a.pure)

if sys.platform == "darwin":
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name="GarlicPS5",
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=False,
        console=False,
        disable_windowed_traceback=False,
        target_arch=None,
        codesign_identity=None,
        entitlements_file=None,
    )
    coll = COLLECT(
        exe,
        a.binaries,
        a.datas,
        strip=False,
        upx=False,
        name="GarlicPS5",
    )
    icon_path = ROOT / "packaging" / "icon.icns"
    app = BUNDLE(
        coll,
        name="GarlicPS5.app",
        icon=str(icon_path) if icon_path.exists() else None,
        bundle_identifier="com.garlicps5.app",
        info_plist={
            "CFBundleName": "GarlicPS5",
            "CFBundleDisplayName": "GarlicPS5",
            "CFBundleShortVersionString": "1.0.0",
            "LSMinimumSystemVersion": "11.0",
            "NSHighResolutionCapable": True,
            "NSAppTransportSecurity": {"NSAllowsLocalNetworking": True},
        },
    )
else:
    icon_path = ROOT / "packaging" / ("icon.ico" if os.name == "nt" else "icon.png")  # noqa: F821
    exe = EXE(
        pyz,
        a.scripts,
        a.binaries,
        a.datas,
        [],
        name="GarlicPS5",
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=False,
        console=False,
        disable_windowed_traceback=False,
        icon=str(icon_path) if icon_path.exists() else None,
    )

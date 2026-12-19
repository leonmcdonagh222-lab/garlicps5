"""Apply the Save Garage 1.67.0 custom changes to an unpacked portable Save Garage folder.
Usage: python packaging/ps5-refresh/patch_sg_package.py <path-to-SaveGarage-folder> <repo-root>"""
import json
import re
import shutil
import sys
from pathlib import Path

root = Path(sys.argv[1])
repo = Path(sys.argv[2]).resolve()
eng = root / "app/engine"
ui = root / "app/ui"


def edit(path, old, new, marker):
    t = path.read_text(encoding="utf-8")
    if marker in t:
        return
    if old not in t:
        raise SystemExit("anchor not found in %s: %r" % (path, old[:90]))
    path.write_text(t.replace(old, new, 1), encoding="utf-8")


# ---- engine: local Josiah Saves only; original relay, pool, Velocity and updater off.
e = eng / "app.py"
edit(e, "if not _old_server or _old_server == 'https://garlicsaves.com':",
     "if True:  # custom build: always use the local Josiah Saves server",
     "custom build: always use the local Josiah Saves server")
edit(e, "def _relay_keys():\n",
     "def _relay_keys():\n    return None  # custom build: original relay is off\n",
     "custom build: original relay is off")
edit(e, "def _backup_service(use=None):\n",
     "def _backup_service(use=None):\n    return None  # custom build: original backup is off\n",
     "custom build: original backup is off")
edit(e, "POOL_KEYS = _pool_keys_service()", "POOL_KEYS = None  # original pool off", "POOL_KEYS = None  # original pool off")
edit(e, "POOL_CRYPT = _pool_crypt_service()", "POOL_CRYPT = None  # original pool off", "POOL_CRYPT = None  # original pool off")
edit(e, "VELOCITY_CRYPT = _velocity_crypt()", "VELOCITY_CRYPT = None  # original Velocity off", "VELOCITY_CRYPT = None  # original Velocity off")
t = e.read_text(encoding="utf-8")
if "VERSION = '1.67.0'" not in t and "VERSION = '1.66.0'" in t:
    e.write_text(t.replace("VERSION = '1.66.0'", "VERSION = '1.67.0'", 1), encoding="utf-8")

edit(eng / "updater.py",
     "def get(self, url, limit, timeout, accept='*/*', sink=None, progress=None, stop=None):\n",
     "def get(self, url, limit, timeout, accept='*/*', sink=None, progress=None, stop=None):\n        raise UpdateError('network', 'Downloads from the original servers are turned off in this build.')\n",
     "Downloads from the original servers are turned off in this build.")

rw = eng / "relayworker.py"
t = rw.read_text(encoding="utf-8")
if "original service off" not in t:
    t2 = re.sub(r"(def available\(self\):\n)(\s+)return bool\(", r"\1\2return False  # original service off\n\2return bool(", t)
    if t2 != t:
        rw.write_text(t2, encoding="utf-8")

# ---- UI: white and blue PS5 theme, no Discord invite check, matching icon.
idx = ui / "index.html"
edit(idx, '  <link rel="stylesheet" href="themes.css">\n',
     '  <link rel="stylesheet" href="themes.css">\n  <link rel="stylesheet" href="ps5-theme.css">\n',
     'href="ps5-theme.css"')
edit(idx, '  <script defer src="app.js"></script>\n',
     '  <script defer src="app.js"></script>\n  <script defer src="ps5-theme.js"></script>\n',
     'src="ps5-theme.js"')
t = idx.read_text(encoding="utf-8")
if 'src="discord-invite.js"' in t:
    idx.write_text(t.replace('  <script defer src="discord-invite.js"></script>\n', '', 1), encoding="utf-8")
edit(idx, '<meta name="color-scheme" content="dark">\n  <meta name="theme-color" content="#100f27">',
     '<meta name="color-scheme" content="light">\n  <meta name="theme-color" content="#0070d1">',
     '<meta name="color-scheme" content="light">')
shutil.copy(repo / "save-garage-src/ui/ps5-theme.css", ui / "ps5-theme.css")
shutil.copy(repo / "save-garage-src/ui/ps5-theme.js", ui / "ps5-theme.js")
(ui / "art/icon.svg").write_text((repo / "docs/img/save-garage-pfp.svg").read_text(encoding="utf-8"), encoding="utf-8")

# ---- build.json version
bj = root / "app/build.json"
d = json.loads(bj.read_text(encoding="utf-8"))
d["version"] = "1.67.0"
bj.write_text(json.dumps(d, indent=1), encoding="utf-8")
print("PATCHED_SG_PACKAGE")

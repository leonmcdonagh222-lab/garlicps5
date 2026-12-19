"""Apply the Save Garage custom changes to an unpacked portable Save Garage folder.
Usage: python packaging/ps5-refresh/patch_sg_package.py <path-to-SaveGarage-folder> <repo-root>
The remote repo has no Save Garage source tree, so the changes are applied to the downloaded package.
Nothing in the result contacts the original Save Garage, GarlicSaves, Discord, Velocity or GitHub servers."""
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


# ---- engine/app.py: local Josiah Saves only; relay, backup, pool, Velocity, line and asset grant off.
e = eng / "app.py"
edit(e, "if not _old_server or _old_server == 'https://garlicsaves.com':",
     "if True:  # custom build: always use the local Josiah Saves server",
     "always use the local Josiah Saves server")
edit(e, "def _relay_keys():\n",
     "def _relay_keys():\n    return None  # custom build: original relay is off\n",
     "custom build: original relay is off")
edit(e, "def _backup_service(use=None):\n",
     "def _backup_service(use=None):\n    return None  # custom build: original backup is off\n",
     "custom build: original backup is off")
edit(e, "POOL_KEYS = _pool_keys_service()", "POOL_KEYS = None  # original pool off", "POOL_KEYS = None  # original pool off")
edit(e, "POOL_CRYPT = _pool_crypt_service()", "POOL_CRYPT = None  # original pool off", "POOL_CRYPT = None  # original pool off")
edit(e, "VELOCITY_CRYPT = _velocity_crypt()", "VELOCITY_CRYPT = None  # original Velocity off", "VELOCITY_CRYPT = None  # original Velocity off")
edit(e, "ASSET_GRANTS = assetgrant.Grants(version=VERSION)",
     "ASSET_GRANTS = None  # custom build: original asset grant off",
     "custom build: original asset grant off")
edit(e, "def line_on():\n    forced = saveline.env_setting()",
     "def line_on():\n    return False  # custom build: original waiting line off\n    forced = saveline.env_setting()",
     "custom build: original waiting line off")
t = e.read_text(encoding="utf-8")
if "VERSION = '1.67.1'" not in t and "VERSION = '1.66.0'" in t:
    e.write_text(t.replace("VERSION = '1.66.0'", "VERSION = '1.67.1'", 1), encoding="utf-8")

# ---- engine/updater.py: no update check or download from GitHub.
edit(eng / "updater.py",
     "def get(self, url, limit, timeout, accept='*/*', sink=None, progress=None, stop=None):\n",
     "def get(self, url, limit, timeout, accept='*/*', sink=None, progress=None, stop=None):\n        raise UpdateError('network', 'Downloads from the original servers are turned off in this build.')\n",
     "Downloads from the original servers are turned off in this build.")

# ---- engine/relayworker.py: relay and pool services never available.
rw = eng / "relayworker.py"
t = rw.read_text(encoding="utf-8")
if "original service off" not in t:
    t2 = re.sub(r"(def available\(self\):\n)(\s+)return bool\(", r"\1\2return False  # original service off\n\2return bool(", t)
    if t2 != t:
        rw.write_text(t2, encoding="utf-8")

# ---- engine/models3d.py: 3D model host on savegarage.dev is off; no Discord in the page policy.
m = eng / "models3d.py"
edit(m, "DEFAULT_ASSETS = 'https://savegarage.dev/assets3d/'",
     "DEFAULT_ASSETS = ''  # custom build: models from the original site are off",
     "models from the original site are off")
edit(m, "    return settings(cfg)['assetsBase'] == DEFAULT_ASSETS",
     "    return bool(DEFAULT_ASSETS) and settings(cfg)['assetsBase'] == DEFAULT_ASSETS",
     "bool(DEFAULT_ASSETS) and")
edit(m, "connect, img = [\"'self'\", 'blob:', 'https://discord.com'], [\"'self'\", 'data:', 'blob:']",
     "connect, img = [\"'self'\", 'blob:'], [\"'self'\", 'data:', 'blob:']",
     "connect, img = [\"'self'\", 'blob:']")
edit(m, "'source': 'Save Garage 3D models, exported from the game files, hosted at savegarage.dev'",
     "'source': '3D models are off in this custom build'",
     "3D models are off in this custom build")

# ---- engine/pagecheck.py: fallback page links go nowhere.
pc = eng / "pagecheck.py"
edit(pc, "SITE = ('https://savegarage.dev', 'savegarage.dev')\nRELEASES = ('https://github.com/NotHGM/save-garage/releases', 'github.com/NotHGM/save-garage/releases')",
     "SITE = ('#', 'Josiah Modz custom build')\nRELEASES = ('#', 'this release')",
     "Josiah Modz custom build')\nRELEASES")

# ---- engine/garlic.py: default server is the local Josiah Saves app; project link is ours.
g = eng / "garlic.py"
t = g.read_text(encoding="utf-8")
t2 = t.replace("DEFAULT_SERVER = 'https://garlicsaves.com'", "DEFAULT_SERVER = 'http://127.0.0.1:47321'")
t2 = t2.replace("PROJECT_URL = 'https://github.com/NotHGM/save-garage'", "PROJECT_URL = 'https://github.com/leonmcdonagh222-lab/garlicps5'")
if t2 != t:
    g.write_text(t2, encoding="utf-8")

# ---- UI: white and blue PS5 theme, no Discord invite check, matching profile picture.
idx = ui / "index.html"
edit(idx, '  <link rel="stylesheet" href="themes.css">\n',
     '  <link rel="stylesheet" href="themes.css">\n  <link rel="stylesheet" href="ps5-theme.css">\n',
     'href="ps5-theme.css"')
edit(idx, '  <script defer src="app.js"></script>\n',
     '  <script defer src="ps5-theme.js"></script>\n  <script defer src="app.js"></script>\n',
     'src="ps5-theme.js"')
t = idx.read_text(encoding="utf-8")
if 'src="discord-invite.js"' in t:
    idx.write_text(t.replace('  <script defer src="discord-invite.js"></script>\n', '', 1), encoding="utf-8")
edit(idx, '<meta name="color-scheme" content="dark">\n  <meta name="theme-color" content="#100f27">',
     '<meta name="color-scheme" content="light">\n  <meta name="theme-color" content="#0070d1">',
     '<meta name="color-scheme" content="light">')
shutil.copy(repo / "save-garage-src/ui/ps5-theme.css", ui / "ps5-theme.css")
shutil.copy(repo / "save-garage-src/ui/ps5-theme.js", ui / "ps5-theme.js")
(ui / "art/pfp.svg").write_text((repo / "docs/img/save-garage-pfp.svg").read_text(encoding="utf-8"), encoding="utf-8")
(ui / "art/icon.svg").write_text((repo / "docs/img/save-garage-pfp.svg").read_text(encoding="utf-8"), encoding="utf-8")

# ---- engine/app.py: update state is off; no notes link to GitHub.
edit(e, "def update_state():\n    \"\"\"state.update for the page (docs/API.md): the updater's status, plus whether Restart now can be used.\"\"\"\n    u = UPDATER.public()\n",
     "def update_state():\n    # updates are off in this custom build.\n    return {'auto': False, 'mode': 'off', 'why': 'custom', 'flavour': None, 'status': 'idle', 'current': VERSION, 'latest': None, 'error': None, 'progress': None, 'total': None, 'checked': 0, 'installed': None, 'notes': '', 'phase': None, 'skip': None, 'chosen': None, 'action': None, 'canRestart': False, 'restarting': False}\n    u = UPDATER.public()\n",
     "updates are off in this custom build.")

# ---- build.json version
bj = root / "app/build.json"
d = json.loads(bj.read_text(encoding="utf-8"))
d["version"] = "1.67.1"
bj.write_text(json.dumps(d, indent=1), encoding="utf-8")
print("PATCHED_SG_PACKAGE")

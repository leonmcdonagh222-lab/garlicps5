"""Apply the JOSIAH SAVE EDITOR custom changes to an unpacked portable Save Garage folder.
Usage: python packaging/ps5-refresh/patch_sg_package.py <path-to-SaveGarage-folder> <repo-root>
The remote repo has no Save Garage source tree, so the changes are applied to the downloaded package.
Nothing in the result contacts the original Save Garage, GarlicSaves, Discord, Velocity or GitHub servers."""
import json
import os
import re
import shutil
import sys
from pathlib import Path

root = Path(sys.argv[1])
repo = Path(sys.argv[2]).resolve()
eng = root / "app/engine"
ui = root / "app/ui"
VERSION = "1.69.0"


def edit(path, old, new, marker):
    t = path.read_text(encoding="utf-8")
    if marker in t:
        return
    if old not in t:
        raise SystemExit("anchor not found in %s: %r" % (path, old[:90]))
    path.write_text(t.replace(old, new, 1), encoding="utf-8")


def regex_edit(path, pattern, repl, flags=re.S):
    t = path.read_text(encoding="utf-8")
    t2 = re.sub(pattern, repl, t, flags=flags)
    if t2 != t:
        path.write_text(t2, encoding="utf-8")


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

# Keep the saved local Josiah Saves sign-in between starts. Only drop a key that belonged to the old server.
edit(e,
     "            if isinstance(cur, dict) and isinstance(cur.get(SIGNED_IN), dict):\n"
     "                save_config(remove=(SIGNED_IN,), serverUrl=CFG['serverUrl'])\n"
     "            else:\n"
     "                save_config(serverUrl=CFG['serverUrl'])",
     "            old = str((cur or {}).get('serverUrl') or '').strip().rstrip('/').lower() if isinstance(cur, dict) else ''\n"
     "            local = CFG['serverUrl'].strip().rstrip('/').lower()\n"
     "            if isinstance(cur, dict) and isinstance(cur.get(SIGNED_IN), dict) and old != local:\n"
     "                save_config(remove=(SIGNED_IN,), serverUrl=CFG['serverUrl'])\n"
     "            else:\n"
     "                save_config(serverUrl=CFG['serverUrl'])",
     "and old != local")

# Start the local Josiah Saves app if it is closed before asking it for a sign-in code.
edit(e,
     "    try:\n        got = G.sign_in(on_code, stop, on_wait=on_wait)\n",
     "    try:\n        try:\n            import desklaunch\n            if '127.0.0.1' in G.server or 'localhost' in G.server:\n                desklaunch.ensure_josiah()\n        except Exception:\n            pass\n        got = G.sign_in(on_code, stop, on_wait=on_wait)\n",
     "desklaunch.ensure_josiah()")

# Open in a desktop app window (app mode) instead of a browser tab.
edit(e, "    import webbrowser\n    owner = privports.sudo_owner() if MAC else None\n",
     "    try:\n        import desklaunch                      # custom build: open in a desktop app window, not a browser tab\n"
     "        if desklaunch.open_window(url):\n"
     "            return True\n"
     "    except Exception:\n"
     "        pass\n"
     "    import webbrowser\n    owner = privports.sudo_owner() if MAC else None\n",
     "import desklaunch                      # custom build: open in a desktop app window")
t = e.read_text(encoding="utf-8")
if "VERSION = '%s'" % VERSION not in t:
    t2 = re.sub(r"^VERSION = '[^']+'", "VERSION = '%s'" % VERSION, t, count=1, flags=re.M)
    if t2 == t:
        raise SystemExit("version line not found in app.py")
    e.write_text(t2, encoding="utf-8")

# ---- engine/desklaunch.py: desktop app window helper and Josiah Saves starter.
shutil.copy(repo / "save-garage-src/engine/desklaunch.py", eng / "desklaunch.py")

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

# ---- engine/app.py: update state is off; no notes link to GitHub.
edit(e, "def update_state():\n    \"\"\"state.update for the page (docs/API.md): the updater's status, plus whether Restart now can be used.\"\"\"\n    u = UPDATER.public()\n",
     "def update_state():\n    # updates are off in this custom build.\n    return {'auto': False, 'mode': 'off', 'why': 'custom', 'flavour': None, 'status': 'idle', 'current': VERSION, 'latest': None, 'error': None, 'progress': None, 'total': None, 'checked': 0, 'installed': None, 'notes': '', 'phase': None, 'skip': None, 'chosen': None, 'action': None, 'canRestart': False, 'restarting': False}\n    u = UPDATER.public()\n",
     "updates are off in this custom build.")

# ---- UI: name, white and blue PS5 theme, no premium/Discord/update controls, matching profile picture.
idx = ui / "index.html"
edit(idx, "<title>Save Garage</title>", "<title>JOSIAH SAVE EDITOR</title>", "<title>JOSIAH SAVE EDITOR</title>")
edit(idx, 'alt="Save Garage" width="182"', 'alt="JOSIAH SAVE EDITOR" width="182"', 'alt="JOSIAH SAVE EDITOR" width="182"')
edit(idx, '<span class="brand-sub">Story saves for GTA VI on PS5</span>',
     '<span class="brand-sub">JOSIAH SAVE EDITOR</span>', '<span class="brand-sub">JOSIAH SAVE EDITOR</span>')
edit(idx, '  <link rel="stylesheet" href="themes.css">\n',
     '  <link rel="stylesheet" href="themes.css">\n  <link rel="stylesheet" href="ps5-theme.css">\n',
     'href="ps5-theme.css"')
edit(idx, '  <script defer src="app.js"></script>\n',
     '  <script defer src="ps5-theme.js"></script>\n  <script defer src="app.js"></script>\n',
     'src="ps5-theme.js"')
edit(idx, '<meta name="color-scheme" content="dark">\n  <meta name="theme-color" content="#100f27">',
     '<meta name="color-scheme" content="light">\n  <meta name="theme-color" content="#0070d1">',
     '<meta name="color-scheme" content="light">')
# Remove the old wordmark and use the matching profile picture in the header.
regex_edit(idx, r'<img src="art/wordmark\.svg"[^>]*>', '<img src="art/pfp.svg" alt="JOSIAH SAVE EDITOR" width="44" height="44">')
regex_edit(idx, r'<title>[^<]*</title>', '<title>JOSIAH SAVE EDITOR</title>')
regex_edit(idx, r'<span class="brand-sub">[^<]*</span>', '<span class="brand-sub">JOSIAH SAVE EDITOR</span>')
# Remove premium, Discord and update markup at the source.
for pat in (
    r'<script defer src="discord-invite\.js"></script>\s*',
    r'<button class="mast-pill" id="discord-pill".*?</button>\s*',
    r'<button class="mast-pill" id="support-pill".*?</button>\s*',
    r'<a class="mast-pill" id="vip-pill".*?</a>\s*',
    r'<button class="mast-pill" id="update-pill".*?</button>\s*',
    r'<button class="link support-link".*?</button>\s*',
    r'<a class="support-link vip-link".*?</a>\s*',
    r'<a href="https://github\.com/NotHGM/save-garage".*?</a>\s*',
):
    regex_edit(idx, pat, '')
regex_edit(idx, r'<div class="update" id="update".*?</div>', '')
regex_edit(idx, r'id="discord-pill"[^>]*>.*?</button>', '')
regex_edit(idx, r'data-act="support"[^>]*>.*?</button>', '')
regex_edit(idx, r'data-act="vip"[^>]*>.*?</a>', '')

ui_art = ui / "art"
master_pfp = (repo / "docs/img/save-garage-pfp.svg").read_text(encoding="utf-8")
(ui_art / "pfp.svg").write_text(master_pfp, encoding="utf-8")
(ui_art / "icon.svg").write_text(master_pfp, encoding="utf-8")
(ui_art / "wordmark.svg").write_text(master_pfp, encoding="utf-8")
shutil.copy(repo / "save-garage-src/ui/ps5-theme.css", ui / "ps5-theme.css")
shutil.copy(repo / "save-garage-src/ui/ps5-theme.js", ui / "ps5-theme.js")

# ---- Launchers: new name, no console window on Windows, no Terminal window on macOS app.
bat = root / "Start Save Garage.bat"
if bat.exists():
    bat.unlink()
if (root / "app/python/pythonw.exe").exists() or os.name == 'nt':
    vbs = root / "Open JOSIAH SAVE EDITOR.vbs"
    vbs.write_text(
        'Set sh = CreateObject("WScript.Shell")\r\n'
        'dir = Left(WScript.ScriptFullName, InStrRev(WScript.ScriptFullName, "\\"))\r\n'
        'Set fso = CreateObject("Scripting.FileSystemObject")\r\n'
        'exe = dir & "app\\python\\pythonw.exe"\r\n'
        'If Not fso.FileExists(exe) Then exe = dir & "app\\python\\python.exe"\r\n'
        'sh.CurrentDirectory = dir\r\n'
        'sh.Run """" & exe & """ """ & dir & "app\\engine\\main.py"" --open", 0, False\r\n',
        encoding="ascii",
    )
readme_win = root / "README.txt"
if readme_win.exists():
    t = readme_win.read_text(encoding="utf-8", errors="ignore")
    t = t.replace("Save Garage for Windows 10 and 11", "JOSIAH SAVE EDITOR for Windows 10 and 11")
    t = t.replace('Double-click "Start Save Garage.bat". If Windows SmartScreen appears, click More info, then Run anyway.',
                  'Double-click "Open JOSIAH SAVE EDITOR.vbs". It opens as a desktop app window, with no command window. If Windows SmartScreen appears, click More info, then Run anyway.')
    t = t.replace("3. Your browser opens Save Garage. Follow the steps on screen.",
                  "3. JOSIAH SAVE EDITOR opens in its own window. Follow the steps on screen.")
    readme_win.write_text(t, encoding="utf-8")
cmd_file = root / "Start Save Garage.command"
if cmd_file.exists():
    t = cmd_file.read_text(encoding="utf-8")
    cmd_file.write_text(t.replace("Save Garage", "JOSIAH SAVE EDITOR"), encoding="utf-8")

# ---- build.json version
bj = root / "app/build.json"
d = json.loads(bj.read_text(encoding="utf-8"))
d["version"] = VERSION
d["name"] = "JOSIAH SAVE EDITOR"
bj.write_text(json.dumps(d, indent=1), encoding="utf-8")
print("PATCHED_SG_PACKAGE")

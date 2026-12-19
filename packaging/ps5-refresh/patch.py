"""Josiah Modz PS5 refresh. Run from the repo root: python packaging/ps5-refresh/patch.py
Every edit is checked. Safe to run again: done edits are skipped."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHANGED = []


def edit(rel, old, new, marker=None):
    p = ROOT / rel
    t = p.read_text(encoding="utf-8")
    if marker and marker in t:
        return
    if old not in t:
        raise SystemExit("anchor not found in %s: %r" % (rel, old[:100]))
    p.write_text(t.replace(old, new, 1), encoding="utf-8")
    CHANGED.append(rel)


# ---- Josiah Saves: Save Garage sign-in fix (typed code was shadowed by an empty hidden field)
edit("routes/device_auth.py",
     '        form = await request.form\n        action = form.get("action", "")\n        code = form.get("code", code).strip()\n',
     '        form = await request.form\n        action = form.get("action", "")\n        # Take the first code field that has a value (the form has two).\n        entered = [v.strip() for v in form.getlist("code") if v and v.strip()] if hasattr(form, "getlist") else []\n        code = (entered[0] if entered else form.get("code", code)).strip()\n',
     marker="# Take the first code field that has a value")
edit("templates/device.html",
     '        <form method="POST">\n            <input type="hidden" name="action" value="login">\n            <input type="hidden" name="code" value="{{ code }}">\n            <label>Code from Save Garage\n                <input type="text" name="code" value="{{ code }}" placeholder="ABCD-EFGH">\n            </label>',
     '        <form method="POST">\n            <input type="hidden" name="action" value="login">\n            <label>Code from Save Garage\n                <input type="text" name="code" value="{{ code }}" placeholder="ABCD-EFGH" autocomplete="off" required>\n            </label>',
     marker='placeholder="ABCD-EFGH" autocomplete="off" required')

# ---- Josiah Saves: remove Ko-fi / donor / premium parts
p = ROOT / "app.py"
t = p.read_text(encoding="utf-8")
if "kofi_bp" in t:
    t = t.replace("    from routes.kofi import kofi_bp\n", "").replace("    app.register_blueprint(kofi_bp)\n", "")
    p.write_text(t, encoding="utf-8")
    CHANGED.append("app.py")

edit("routes/main.py",
     '''@main_bp.route("/donate")
async def donate():
    supporters = []
    anonymous_count = 0
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT from_name, is_subscription_payment, tier_name "
            "FROM kofi_supporters "
            "WHERE LOWER(COALESCE(from_name, '')) != 'anonymous' "
            "ORDER BY created_at DESC LIMIT 200"
        )
        supporters = group_supporters([dict(r) for r in await cursor.fetchall()])
        cursor = await db.execute(
            "SELECT COUNT(*) FROM kofi_supporters "
            "WHERE LOWER(COALESCE(from_name, '')) = 'anonymous'"
        )
        anonymous_count = (await cursor.fetchone())[0]
    finally:
        await db.close()

    return await render_template(
        "donate.html",
        supporters=supporters,
        anonymous_count=anonymous_count,
    )
''',
     '''@main_bp.route("/donate")
async def donate():
    # Premium and donation parts are removed from Josiah Saves.
    return await render_template("donate.html", supporters=[], anonymous_count=0)
''', marker="Premium and donation parts are removed from Josiah Saves.")

(ROOT / "templates/donate.html").write_text('''{% extends "base.html" %}
{% block title %}Josiah Saves is free{% endblock %}
{% block content %}
<h1>Josiah Saves is free</h1>
<p>Josiah Saves has no subscriptions, premium plans, donations or paid features. Every tool is open to every user.</p>
<p>There is no Discord server or community chat for this build.</p>
<p><a class="btn btn-primary" href="{{ url_for('main.dashboard') }}">Go to the dashboard</a></p>
{% endblock %}
''', encoding="utf-8")

job = ROOT / "templates/job_status.html"
t = job.read_text(encoding="utf-8")
t2 = re.sub(r"\{% block footer_text %\}.*?\{% endblock %\}", "{% block footer_text %}<p style=\"font-size:0.8rem; color: var(--text-2);\">Josiah Saves is free. No donations, subscriptions or ads.</p>{% endblock %}", t, count=1, flags=re.S)
if t2 != t:
    job.write_text(t2, encoding="utf-8")
    CHANGED.append("templates/job_status.html")

land = ROOT / "templates/landing_aprilfools.html"
if land.exists():
    t = land.read_text(encoding="utf-8")
    t2 = re.sub(r'\s*<div style="font-size:0\.8rem;[^>]*>Support on Ko-fi</div>\s*<a href="https://ko-fi\.com/earthonion".*?</a>', "", t, flags=re.S)
    if t2 != t:
        land.write_text(t2, encoding="utf-8")
        CHANGED.append("templates/landing_aprilfools.html")

# ---- Josiah Saves: no download of worker updates from the original GitHub
edit("routes/api.py",
     'def _cached_worker_elf(platform):\n    """Return path to a fresh copy of garlic-worker-{platform}.elf.',
     'def _cached_worker_elf(platform):\n    """Custom build: worker updates do not contact the original server."""\n    raise OSError("Worker updates are turned off in Josiah Saves. Install the worker file yourself.")\n    """Return path to a fresh copy of garlic-worker-{platform}.elf.',
     marker="Custom build: worker updates do not contact the original server.")

c = ROOT / "routes/contribute.py"
t = c.read_text(encoding="utf-8")
if 'https://git.earthonion.com/earthonion/garlic-worker/releases' in t:
    c.write_text(t.replace('https://git.earthonion.com/earthonion/garlic-worker/releases', '#'), encoding="utf-8")
    CHANGED.append("routes/contribute.py")

def strip_fonts(rel):
    p = ROOT / rel
    if not p.exists():
        return
    t = p.read_text(encoding="utf-8")
    t2 = re.sub(r'\s*<link rel="preconnect" href="https://fonts\.googleapis\.com">\s*<link rel="preconnect" href="https://fonts\.gstatic\.com" crossorigin>\s*<link href="https://fonts\.googleapis\.com/css2\?family=[^"]+" rel="stylesheet">', "", t)
    if t2 != t:
        p.write_text(t2, encoding="utf-8")
        CHANGED.append(rel)

strip_fonts("templates/base.html")

# ---- Save Garage: load the PS5 theme last
edit("save-garage-src/ui/index.html",
     '  <link rel="stylesheet" href="themes.css">\n',
     '  <link rel="stylesheet" href="themes.css">\n  <link rel="stylesheet" href="ps5-theme.css">\n',
     marker='href="ps5-theme.css"')
edit("save-garage-src/ui/index.html",
     '  <script defer src="app.js"></script>\n',
     '  <script defer src="app.js"></script>\n  <script defer src="ps5-theme.js"></script>\n',
     marker='src="ps5-theme.js"')
edit("save-garage-src/ui/index.html",
     '<meta name="color-scheme" content="dark">\n  <meta name="theme-color" content="#100f27">',
     '<meta name="color-scheme" content="light">\n  <meta name="theme-color" content="#0070d1">',
     marker='<meta name="color-scheme" content="light">')

# ---- Save Garage engine: always local Josiah Saves; original relay, pool, Velocity and updater are off
E = "save-garage-src/engine/app.py"
edit(E, "if not _old_server or _old_server == 'https://garlicsaves.com':",
     "if True:  # custom build: always use the local Josiah Saves server",
     marker="custom build: always use the local Josiah Saves server")
edit(E, "def _relay_keys():\n",
     "def _relay_keys():\n    return None  # custom build: original relay is off\n",
     marker="custom build: original relay is off")
edit(E, "def _backup_service(use=None):\n",
     "def _backup_service(use=None):\n    return None  # custom build: original backup is off\n",
     marker="custom build: original backup is off")
edit(E, "POOL_KEYS = _pool_keys_service()", "POOL_KEYS = None  # original pool off", marker="POOL_KEYS = None  # original pool off")
edit(E, "POOL_CRYPT = _pool_keys_service()".replace("keys", "crypt"), "POOL_CRYPT = None  # original pool off", marker="POOL_CRYPT = None  # original pool off")
edit(E, "VELOCITY_CRYPT = _velocity_crypt()", "VELOCITY_CRYPT = None  # original Velocity off", marker="VELOCITY_CRYPT = None  # original Velocity off")
p = ROOT / E
t = p.read_text(encoding="utf-8")
if "VERSION = '1.66.0'" in t:
    p.write_text(t.replace("VERSION = '1.66.0'", "VERSION = '1.67.0'", 1), encoding="utf-8")
    CHANGED.append(E)

edit("save-garage-src/engine/updater.py",
     "def get(self, url, limit, timeout, accept='*/*', sink=None, progress=None, stop=None):\n",
     "def get(self, url, limit, timeout, accept='*/*', sink=None, progress=None, stop=None):\n        raise UpdateError('network', 'Downloads from the original servers are turned off in this build.')\n",
     marker="Downloads from the original servers are turned off in this build.")

rw = ROOT / "save-garage-src/engine/relayworker.py"
t = rw.read_text(encoding="utf-8")
if "original service off" not in t:
    t2 = re.sub(r"(def available\(self\):\n)(\s+)return bool\(", r"\1\2return False  # original service off\n\2return bool(", t)
    if t2 != t:
        rw.write_text(t2, encoding="utf-8")
        CHANGED.append("save-garage-src/engine/relayworker.py")

# icons and favicon come from the matching website profile pictures
(ROOT / "save-garage-src/assets/icon.svg").write_text((ROOT / "docs/img/save-garage-pfp.svg").read_text(encoding="utf-8"), encoding="utf-8")
(ROOT / "static/favicon.svg").write_text((ROOT / "docs/img/josiah-saves-pfp.svg").read_text(encoding="utf-8"), encoding="utf-8")

# ---- Josiah Saves white and blue theme polish
css = ROOT / "static/ps5.css"
t = css.read_text(encoding="utf-8")
mark = "/* Josiah Modz PS5 refresh */"
if mark not in t:
    t += '''

/* Josiah Modz PS5 refresh */
:root { --indigo: #0070d1; --indigo-light: #0a84ff; --cyan: #0a84ff; --cyan-dim: rgba(10, 132, 255, 0.10); }
body { background: #f2f7fd !important; }
body::before {
    background:
        radial-gradient(ellipse 70% 45% at 50% -12%, rgba(0, 112, 209, 0.20) 0%, transparent 72%),
        linear-gradient(rgba(0, 70, 150, 0.03) 1px, transparent 1px),
        linear-gradient(90deg, rgba(0, 70, 150, 0.03) 1px, transparent 1px) !important;
    background-size: 100% 100%, 56px 56px, 56px 56px !important;
}
.sidebar { background: linear-gradient(180deg, #003a8c 0%, #0070d1 100%) !important; }
.sidebar a, .sidebar .nav-label, .sidebar .nav-muted, .sidebar .nav-workers { color: #e8f4ff !important; }
.sidebar a.active { background: #ffffff !important; color: #005cb8 !important; font-weight: 700; }
.topbar { background: linear-gradient(135deg, #003a8c 0%, #0070d1 55%, #2aa3ff 100%) !important; }
.topbar a, .topbar .topbar-link { color: #ffffff !important; }
.topbar .btn-signin { background: #ffffff !important; color: #005cb8 !important; }
.btn-primary, button[type="submit"], .btn.btn-primary { background: linear-gradient(135deg, #0070d1, #0a84ff) !important; border-color: #0070d1 !important; color: #ffffff !important; }
.panel, .card, .auth-form, .tool-card, .stat-card { background: #ffffff !important; border-color: rgba(0, 112, 209, 0.16) !important; }
a { color: #005cb8; }
a[href*="ko-fi.com"], a[href*="discord.gg"], a[href*="discord.com"], a[href*="patreon.com"] { display: none !important; }
'''
    css.write_text(t, encoding="utf-8")
    CHANGED.append("static/ps5.css")

# ---- Version 1.2.0 for Josiah Saves
for rel, old, new in [
    (".github/workflows/build-desktop.yml", 'APP_VERSION: "1.1.0"', 'APP_VERSION: "1.2.0"'),
    (".github/workflows/publish-release.yml", 'default: "1.1.0"', 'default: "1.2.0"'),
    ("desktop.py", "Josiah Saves desktop 1.1.0", "Josiah Saves desktop 1.2.0"),
    ("pyproject.toml", 'version = "1.1.0"', 'version = "1.2.0"'),
    ("packaging/josiahsaves.spec", '"CFBundleShortVersionString": "1.1.0"', '"CFBundleShortVersionString": "1.2.0"'),
    ("packaging/windows-installer.nsi", '!define APP_VERSION "1.1.0"', '!define APP_VERSION "1.2.0"'),
    ("packaging/windows-installer.nsi", 'VIProductVersion "1.1.0.0"', 'VIProductVersion "1.2.0.0"'),
    ("scripts/build-linux-packages.sh", 'VERSION="${2:-1.1.0}"', 'VERSION="${2:-1.2.0}"'),
]:
    path = ROOT / rel
    if path.exists():
        s = path.read_text(encoding="utf-8")
        if old in s:
            path.write_text(s.replace(old, new, 1), encoding="utf-8")
            CHANGED.append(rel)

# ---- Website: white and blue PS5 look, new versions, no paid/Discord talk
site = ROOT / "docs/index.html"
s = site.read_text(encoding="utf-8")
if "ps5-theme.css" not in s:
    s = s.replace("</head>", '<link rel="stylesheet" href="ps5-theme.css">\n</head>', 1)
s = s.replace('<meta name="theme-color" content="#12051f">', '<meta name="theme-color" content="#0070d1">')
for a, b in [
    ("Version 1.1.0", "Version 1.2.0"), ("Version 1.66.0 custom", "Version 1.67.0 custom"),
    ("Josiah Saves 1.1.0", "Josiah Saves 1.2.0"), ("Save Garage 1.66.0 custom", "Save Garage 1.67.0 custom"),
    ("releases/tag/v1.1.0", "releases/tag/v1.2.0"), ("releases/download/v1.1.0/", "releases/download/v1.2.0/"),
    ("JosiahSaves-Setup-1.1.0.exe", "JosiahSaves-Setup-1.2.0.exe"), ("JosiahSaves-1.1.0-macOS", "JosiahSaves-1.2.0-macOS"), ("JosiahSaves-1.1.0-x86_64", "JosiahSaves-1.2.0-x86_64"),
    ("save-garage-custom-1.66.0", "save-garage-custom-1.67.0"), ("/SaveGarage-Setup-1.66.0.exe", "/SaveGarage-Setup-1.67.0.exe"), ("/SaveGarage-1.66.0-macOS.dmg", "/SaveGarage-1.67.0-macOS.dmg"), ("/SaveGarage-1.66.0-x86_64.AppImage", "/SaveGarage-1.67.0-x86_64.AppImage"),
    ("It says \u201cSign in to Josiah Saves\u201d, links to your local app, and stays linked when official updates come.", "It signs in through your local Josiah Saves app and keeps your settings."),
    ("<span><b>Auto-updates</b> from the official signed Save Garage releases.</span>", "<span><b>Stays local.</b> It does not call the original Save Garage servers.</span>"),
    ("<span><b>PS5-style interface</b> with fast tools for saves.</span>", "<span><b>White and blue PS5 look</b> with fast tools for saves.</span>"),
    ("<span><b>Save Garage sign-in</b> with a simple approval code.</span>", "<span><b>Free forever.</b> No premium plans, subscriptions, donations or Discord links.</span>"),
    ("This custom build keeps the credit and only adds the Josiah Saves link and labels.", "This custom build keeps the credit and adds the local Josiah Saves sign-in, a white and blue PS5 theme, and removes premium and Discord links and calls to the original servers."),
    ("This site uses an original neon sunset style.", "This site uses a white and blue PS5 style with no subscriptions, premium plans or Discord links."),
]:
    s = s.replace(a, b)
site.write_text(s, encoding="utf-8")
CHANGED.append("docs/index.html")
print("changed files:", ", ".join(sorted(set(CHANGED))) or "none")

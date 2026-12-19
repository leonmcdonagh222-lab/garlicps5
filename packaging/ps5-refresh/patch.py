"""Josiah Modz PS5 refresh for the Josiah Saves app and the website.
Run from the repo root: python packaging/ps5-refresh/patch.py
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


# ---- Save Garage sign-in fix: the typed code was shadowed by an empty hidden field.
edit("routes/device_auth.py",
     '        code = form.get("code", code).strip()\n',
     '        entered = [v.strip() for v in form.getlist("code") if v and v.strip()] if hasattr(form, "getlist") else []\n        code = (entered[0] if entered else form.get("code", code)).strip()\n',
     marker='entered = [v.strip() for v in form.getlist("code")')
edit("templates/device.html",
     '            <input type="hidden" name="code" value="{{ code }}">\n',
     '', marker='name="code" value="{{ code }}" placeholder="ABCD-EFGH" autocomplete="off"')
edit("templates/device.html",
     'placeholder="ABCD-EFGH">',
     'placeholder="ABCD-EFGH" autocomplete="off" required>', marker='autocomplete="off" required')

# ---- Remove Ko-fi / donor / premium parts.
p = ROOT / "app.py"
t = p.read_text(encoding="utf-8")
if "kofi_bp" in t:
    t = t.replace("    from routes.kofi import kofi_bp\n", "").replace("    app.register_blueprint(kofi_bp)\n", "")
    p.write_text(t, encoding="utf-8")
    CHANGED.append("app.py")

mp = ROOT / "routes/main.py"
t = mp.read_text(encoding="utf-8")
if "Premium and donation" not in t:
    t2 = re.sub(r'@main_bp\.route\("/donate"\)\nasync def donate\(\):.*?\n\n\n', '@main_bp.route("/donate")\nasync def donate():\n    # Premium and donation parts are removed from Josiah Saves.\n    return await render_template("donate.html", supporters=[], anonymous_count=0)\n\n\n', t, count=1, flags=re.S)
    if t2 == t:
        raise SystemExit("donate route anchor not found")
    mp.write_text(t2, encoding="utf-8")
    CHANGED.append("routes/main.py")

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

# ---- No worker-update download from the original GitHub.
edit("routes/api.py",
     'def _cached_worker_elf(platform):\n',
     'def _cached_worker_elf(platform):\n    raise OSError("Worker updates are turned off in Josiah Saves. Install the worker file yourself.")\n',
     marker="Worker updates are turned off in Josiah Saves.")
c = ROOT / "routes/contribute.py"
t = c.read_text(encoding="utf-8")
if 'https://git.earthonion.com/earthonion/garlic-worker/releases' in t:
    c.write_text(t.replace('https://git.earthonion.com/earthonion/garlic-worker/releases', '#'), encoding="utf-8")
    CHANGED.append("routes/contribute.py")

# ---- No Google Fonts request: use the system font.
for rel in ("templates/base.html",):
    p = ROOT / rel
    if p.exists():
        t = p.read_text(encoding="utf-8")
        t2 = re.sub(r'\s*<link rel="preconnect" href="https://fonts\.googleapis\.com">\s*<link rel="preconnect" href="https://fonts\.gstatic\.com" crossorigin>\s*<link href="https://fonts\.googleapis\.com/css2\?family=[^"]+" rel="stylesheet">', "", t)
        if t2 != t:
            p.write_text(t2, encoding="utf-8")
            CHANGED.append(rel)

# ---- Favicon from the matching profile picture.
(ROOT / "static/favicon.svg").write_text((ROOT / "docs/img/josiah-saves-pfp.svg").read_text(encoding="utf-8"), encoding="utf-8")

# ---- White and blue theme polish for Josiah Saves.
css = ROOT / "static/ps5.css"
t = css.read_text(encoding="utf-8")
if "/* Josiah Modz PS5 refresh */" not in t:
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

# ---- Version 1.2.0.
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

# ---- Website: white and blue PS5 look, new versions, no paid/Discord talk.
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

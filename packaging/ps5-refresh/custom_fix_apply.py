"""Apply the custom login, UI, cleanup and launcher fixes to the repository tree.
Usage: python packaging/ps5-refresh/custom_fix_apply.py [repo-root]"""
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]


def text(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def put(rel, value):
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(value, encoding="utf-8")


def sub(rel, old, new, count=1):
    t = text(rel)
    if old not in t:
        raise SystemExit("anchor missing in %s: %r" % (rel, old[:90]))
    t = t.replace(old, new, count)
    put(rel, t)


def resub(rel, pattern, repl, flags=re.S, required=False):
    t = text(rel)
    t2, n = re.subn(pattern, repl, t, flags=flags)
    if required and n == 0:
        raise SystemExit("pattern missing in %s: %r" % (rel, pattern[:90]))
    if t2 != t:
        put(rel, t2)


# ---- Josiah Saves: remove premium, donation and supporter code ---------------------------------
sub("app.py", "from utils.extras import group_supporters\n\n", "")
t = text("app.py")
start = t.find("        footer_supporters = []")
end = t.find("        return dict(", start)
if start != -1 and end != -1:
    t = t[:start] + t[end:]
    t = t.replace(
        "            footer_supporters=footer_supporters,\n            footer_anonymous_count=footer_anonymous_count,\n",
        "",
    )
    put("app.py", t)

sub("routes/main.py", "from utils.extras import group_supporters\n", "")
resub("routes/main.py", r'@main_bp\.route\("/donate"\)\nasync def donate\(\):\n.*?\n\n\n', "", required=False)

sub("routes/jobs.py", "from utils.extras import group_supporters\n", "")
resub("routes/jobs.py",
      r"    supporters = \[\]\n    anonymous_count = 0\n    if job\.status == \"done\":\n.*?\n    return await render_template\(\n        \"job_status\.html\",\n        job=job,\n        queue_position=queue_position,\n        queue_total=queue_total,\n        supporters=supporters,\n        anonymous_count=anonymous_count,\n        throttle_pending=_throttle_pending,\n    \)",
      "    return await render_template(\n        \"job_status.html\",\n        job=job,\n        queue_position=queue_position,\n        queue_total=queue_total,\n        throttle_pending=_throttle_pending,\n    )", required=False)

sub("routes/api_v1.py", '"SELECT username, supporter_until FROM users WHERE id = ?", (user_id,)',
    '"SELECT username FROM users WHERE id = ?", (user_id,)')
resub("routes/api_v1.py",
      r'    return jsonify\(\n        \{\n            "username": row\["username"\],\n            "supporter": False,\n            "supporter_until": None,\n            "subscription_type": None,\n            "auto_renew": None,\n            "next_renewal": None,\n        \}\n    \)',
      '    return jsonify({"username": row["username"]})', required=False)
resub("routes/device_auth.py",
      r'                    "username": user\["username"\] if user else "",\n                    "supporter": False,\n                    "supporter_until": None,\n',
      '                    "username": user["username"] if user else "",\n', required=False)
resub("models.py", r"\nCREATE TABLE IF NOT EXISTS kofi_supporters \(.*?\n\);\n", "\n", required=False)
resub("models.py", r'    "ALTER TABLE users ADD COLUMN kofi_claim_code TEXT",\n    "ALTER TABLE users ADD COLUMN supporter_until TIMESTAMP",\n', "", required=False)
resub("utils/extras.py", r"def group_supporters\(rows: list\[dict\]\) -> list\[dict\]:\n.*?\n    return list\(grouped\.values\(\)\)\n\n\n", "", required=False)
sub("templates/job_status.html", "{% block supporters_footer %}{% endblock %}\n", "")
sub("templates/job_status.html", "Josiah Saves is free. No donations, subscriptions or ads.", "Josiah Saves is free. No subscriptions or ads.")

# ---- Entitlement page works offline: parse the database on the local server --------------------
sub("routes/tools.py", '@tools_bp.route("/tools/api/entitlements", methods=["POST"])\n@login_required\nasync def api_submit_entitlements():', '''@tools_bp.route("/tools/api/entitlements/parse", methods=["POST"])
@login_required
async def api_parse_entitlements():
    """Read an entitlement database on the local server, with no internet script."""
    import json as _json
    import re as _re
    import sqlite3
    import tempfile

    files = await request.files
    upload = files.get("file")
    if upload is None:
        return jsonify({"ok": False, "error": "No file was uploaded."}), 400
    data = upload.read()
    if not data or len(data) > 64 * 1024 * 1024:
        return jsonify({"ok": False, "error": "The file is empty or too large."}), 400
    is_ps5 = "4.db" in (upload.filename or "").lower()
    entries = []
    table_info = []
    ent_tables = []
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
            tmp.write(data)
            tmp_path = tmp.name
        conn = sqlite3.connect("file:%s?mode=ro" % tmp_path, uri=True)
        try:
            cur = conn.cursor()
            tables = [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'")]
            for name in tables:
                quoted = name.replace('"', '""')
                try:
                    count = cur.execute('SELECT COUNT(*) FROM "%s"' % quoted).fetchone()[0]
                except Exception:
                    count = 0
                table_info.append({"name": name, "count": count})
                if "entitlement" not in name.lower():
                    continue
                cols = [r[1] for r in cur.execute('PRAGMA table_info("%s")' % quoted)]
                if "JSON" not in cols:
                    continue
                ent_tables.append(name)
                for (row_json,) in cur.execute('SELECT JSON FROM "%s"' % quoted):
                    try:
                        item = _json.loads(row_json)
                    except Exception:
                        continue
                    if not isinstance(item, dict):
                        continue
                    game_id = str(item.get("id") or "")
                    attrs = item.get("entitlementAttributes") if is_ps5 else item.get("entitlement_attributes")
                    if not attrs:
                        attrs = item.get("entitlementAttributes") or item.get("entitlement_attributes") or []
                    pkg_url = ""
                    plat = ""
                    if attrs and isinstance(attrs, list) and isinstance(attrs[0], dict):
                        first = attrs[0]
                        pkg_url = str(first.get("referencePackageUrl") or first.get("reference_package_url") or "")
                        plat = str(first.get("platformId") or first.get("platform_id") or "")
                    meta = item.get("gameMeta") or item.get("game_meta") or {}
                    title = str(meta.get("name") or "") if isinstance(meta, dict) else ""
                    if not title:
                        title = str(item.get("name") or "")
                    product = item.get("product_meta") or item.get("productMeta") or {}
                    content_type = str(product.get("content_type") or product.get("contentType") or "") if isinstance(product, dict) else ""
                    match = _re.search(r"(CUSA\\d{5}|PPSA\\d{5})", game_id)
                    title_id = match.group(1) if match else ""
                    if game_id or title:
                        entries.append({"id": game_id, "title": title, "url": pkg_url,
                                        "title_id": title_id, "content_type": content_type,
                                        "platform": plat or ("ps5" if is_ps5 else "ps4")})
        finally:
            conn.close()
    except sqlite3.Error as exc:
        return jsonify({"ok": False, "error": "Could not read the database: %s" % exc}), 400
    finally:
        if tmp_path:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
    return jsonify({"ok": True, "entries": entries, "table_info": table_info, "ent_tables": len(ent_tables)})


@tools_bp.route("/tools/api/entitlements", methods=["POST"])
@login_required
async def api_submit_entitlements():''')

# ---- desktop.py: always load saved secrets, reuse a running window, version 1.3.0 -------------
sub("desktop.py", 'def prepare_environment(data_dir: Path, resources: Path, port: int) -> Path:\n    """Set env vars for the embedded server and return the env file path."""\n    env_path = ensure_env_file(data_dir)\n    titles_db = ensure_titles_db(data_dir, resources)',
    '''def load_env_file(env_path: Path, data_dir: Path) -> None:
    """Put the saved secrets and database path into this process, whatever its working folder is."""
    try:
        from dotenv import dotenv_values

        values = dotenv_values(env_path)
    except Exception:
        return
    for key in ("SECRET_KEY", "WORKER_SIGNING_KEY", "WORKER_KEY", "DATABASE_PATH"):
        value = str(values.get(key) or "").strip()
        if not value or os.environ.get(key):
            continue
        if key == "DATABASE_PATH" and not os.path.isabs(value):
            value = str(data_dir / value)
        os.environ[key] = value


def server_responding(port: int, timeout: float = 0.7) -> bool:
    """True when another Josiah Saves window already serves this port."""
    import urllib.request

    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=timeout) as resp:
            head = resp.read(4096).decode("utf-8", "ignore")
            return resp.status == 200 and "Josiah Saves" in head
    except Exception:
        return False


def prepare_environment(data_dir: Path, resources: Path, port: int) -> Path:
    """Set env vars for the embedded server and return the env file path."""
    env_path = ensure_env_file(data_dir)
    load_env_file(env_path, data_dir)
    titles_db = ensure_titles_db(data_dir, resources)''')
sub("desktop.py", "        while server.is_alive() and process.poll() is None:", "        while (server is None or server.is_alive()) and process.poll() is None:")
sub("desktop.py", "    open_browser(url)\n    wait_while_running(server)", "    open_browser(url)\n    if server is not None:\n        wait_while_running(server)")
sub("desktop.py", "    try:\n        port = choose_port(args.port)\n        env_path = prepare_environment(data_dir, resources, port)",
    "    try:\n        if not args.port and not args.server and server_responding(DEFAULT_PORT):\n            existing_url = f\"http://127.0.0.1:{DEFAULT_PORT}/\"\n            logger.info(\"Josiah Saves is already running at %s\", existing_url)\n            launch_window(existing_url, data_dir, None)\n            return 0\n        port = choose_port(args.port)\n        env_path = prepare_environment(data_dir, resources, port)")
sub("desktop.py", 'print("Josiah Saves desktop 1.2.0")', 'print("Josiah Saves desktop 1.3.0")')
sub("scripts/build-linux-packages.sh", 'VERSION="${2:-1.2.0}"', 'VERSION="${2:-1.3.0}"')
sub("packaging/windows-installer.nsi", '!define APP_VERSION "1.2.0"', '!define APP_VERSION "1.3.0"')
sub("packaging/windows-installer.nsi", 'VIProductVersion "1.2.0.0"', 'VIProductVersion "1.3.0.0"')
sub("packaging/josiahsaves.spec", '"CFBundleShortVersionString": "1.2.0",', '"CFBundleShortVersionString": "1.3.0",')
sub("packaging/save-garage/windows-installer.nsi", '!define APP_VERSION "1.68.0"', '!define APP_VERSION "1.69.0"')
sub("packaging/save-garage/windows-installer.nsi", 'VIProductVersion "1.68.0.0"', 'VIProductVersion "1.69.0.0"')
sub("packaging/save-garage/windows-installer.nsi", '"$INSTDIR\\Start Save Garage.bat"', '"$INSTDIR\\Open JOSIAH SAVE EDITOR.vbs"', 2)

# One profile picture for both apps and the site.
pfp = text("static/favicon.svg").replace('aria-label="Josiah Saves PS5 profile picture"', 'aria-label="JOSIAH SAVE EDITOR profile picture"')
for rel in ("docs/img/save-garage-pfp.svg",):
    put(rel, pfp)
put("docs/img/josiah-saves-pfp.svg", text("static/favicon.svg"))

# ---- Website 1.3.0 / 1.69.0 -------------------------------------------------------------------
t = text("docs/index.html").replace("1.68.0", "1.69.0").replace("1.2.0", "1.3.0").replace("1.67.0", "1.69.0")
for old, new in [
    ("JOSIAH SAVE EDITOR is the custom Save Garage made for JOSIAHMODZ7. It opens as a desktop app window, not the internet, signs in through your local Josiah Saves app and keeps your settings.",
     "JOSIAH SAVE EDITOR is the custom Save Garage made for JOSIAHMODZ7. It opens as a desktop app window with no command window, signs in through your local Josiah Saves app and keeps you signed in."),
    ("Links to Josiah Saves</b> at 127.0.0.1:47321.", "Links to Josiah Saves</b> at 127.0.0.1:47321 and starts it when needed."),
    ("Desktop app window.</b> Opens in its own window and stays local. It does not call the original Save Garage servers.",
     "Desktop app window.</b> No command window, no browser tab, and no calls to the original servers."),
    ("Keeps your setup</b> in config.json after each update.",
     "Keeps your sign-in</b> and settings between restarts, with the same profile picture as Josiah Saves."),
    ("App installer with the custom profile picture. Adds a shortcut.",
     "Desktop app window with the matching profile picture. Adds a shortcut. No command window."),
    ("Download the app for your system and open it. Keep Josiah Saves running. It listens on <code>127.0.0.1:47321</code>.",
     "Download the app for your system and open it. It opens as a desktop app window and listens on <code>127.0.0.1:47321</code>."),
    ("<h4>Open Save Garage</h4>\n          <p>Download the Save Garage app for your system and open it. The default server is already Josiah Saves.</p>",
     "<h4>Open JOSIAH SAVE EDITOR</h4>\n          <p>Download the app for your system and open it. It opens as a desktop app window with no command window. The default server is already Josiah Saves.</p>"),
    ("<p>In Save Garage, choose Sign in to Josiah Saves. Approve the code in the page that opens. Save Garage signs in by itself.</p>",
     "<p>In JOSIAH SAVE EDITOR, choose Sign in to Josiah Saves. It starts Josiah Saves if needed. Approve the code in the page that opens and you stay signed in.</p>"),
    ("<summary>Does Save Garage still update when Save Garage gets a new version?</summary>\n          <div class=\"answer\">Yes. The official Save Garage auto-updater is left on. When NotHGM releases a new signed Save Garage version, it updates itself. The Josiah Saves link and sign-in stay saved in its config file.</div>",
     "<summary>Does JOSIAH SAVE EDITOR update itself?</summary>\n          <div class=\"answer\">No. Automatic updates are turned off. It never contacts the original Save Garage or GitHub update servers. Your sign-in and settings stay saved in its config file.</div>"),
    ("<summary>Who made Save Garage?</summary>\n          <div class=\"answer\">Save Garage is by NotHGM and contributors, under GPL-3.0. This custom build keeps the credit and adds the local Josiah Saves sign-in, a white and blue PS5 theme, and removes premium and Discord links and calls to the original servers.",
     "<summary>Who made JOSIAH SAVE EDITOR?</summary>\n          <div class=\"answer\">It is a custom build of Save Garage by NotHGM and contributors, under GPL-3.0. This build keeps the credit and adds the local Josiah Saves sign-in, a white and blue PS5 theme, matching profile pictures, and removes premium, subscription and Discord links and calls to the original servers."),
    ("<p>Josiah Saves 1.3.0 · JOSIAH SAVE EDITOR 1.69.0 custom build for JOSIAHMODZ7.</p>",
     "<p>Josiah Saves 1.3.0 · JOSIAH SAVE EDITOR 1.69.0 for JOSIAHMODZ7.</p>"),
]:
    t = t.replace(old, new)
put("docs/index.html", t)

# ---- Remove dead premium, donation, Discord and joke pages/files -------------------------------
for rel in ("templates/donate.html", "templates/landing_aprilfools.html", "utils/helpers.py"):
    p = ROOT / rel
    if p.exists():
        p.unlink()
print("CUSTOM_FIX_APPLIED")

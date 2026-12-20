"""Remove worker-online warnings from Josiah Saves pages and keep local tools open.
Run from the repo root: python packaging/ps5-refresh/no_worker_ui.py"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def edit(rel, old, new):
    p = ROOT / rel
    t = p.read_text(encoding="utf-8")
    if new and new in t:
        return
    if old not in t:
        print("skip (anchor gone):", rel, old[:50].replace("\n", " "))
        return
    p.write_text(t.replace(old, new, 1), encoding="utf-8")
    print("edited:", rel)


edit("templates/base.html",
'''                {% if ps5_workers > 0 %}
                <a href="{{ url_for('decrypt.decrypt') }}" class="{% if p == url_for('decrypt.decrypt') %}active{% endif %}">Decrypt</a>
                <a href="{{ url_for('encrypt.encrypt') }}" class="{% if p == url_for('encrypt.encrypt') %}active{% endif %}">Encrypt</a>
                <a href="{{ url_for('resign.resign') }}" class="{% if p == url_for('resign.resign') %}active{% endif %}">Resign</a>
                <a href="{{ url_for('createsave.createsave') }}" class="{% if p == url_for('createsave.createsave') %}active{% endif %}">Create Save</a>
                {% else %}
                <span class="nav-muted">Connect a PS5 worker to unlock</span>
                {% endif %}
''',
'''                <a href="{{ url_for('decrypt.decrypt') }}" class="{% if p == url_for('decrypt.decrypt') %}active{% endif %}">Decrypt</a>
                <a href="{{ url_for('encrypt.encrypt') }}" class="{% if p == url_for('encrypt.encrypt') %}active{% endif %}">Encrypt</a>
                <a href="{{ url_for('resign.resign') }}" class="{% if p == url_for('resign.resign') %}active{% endif %}">Resign</a>
                <a href="{{ url_for('createsave.createsave') }}" class="{% if p == url_for('createsave.createsave') %}active{% endif %}">Create Save</a>
''')
edit("templates/base.html",
'''            <div class="nav-workers">
                {% if ps5_workers > 0 %}
                <span style="color: var(--green);">&#9679;</span> PS5 workers online: {{ ps5_workers }}
                {% else %}
                <span style="color: var(--amber);">&#9679;</span> No PS5 worker online
                {% endif %}
            </div>
''', '')

edit("templates/dashboard.html",
     '<p>Manage your PS5 accounts, save jobs, and console worker from one place.</p>',
     '<p>Manage your PS5 accounts, save jobs, and local save tools from one place.</p>')
edit("templates/dashboard.html",
'''    {% if ps5_workers > 0 %}
    <span class="dash-pill online"><span class="dot"></span> {{ ps5_workers }} PS5 worker{{ '' if ps5_workers == 1 else 's' }} online</span>
    {% else %}
    <span class="dash-pill offline"><span class="dot"></span> No PS5 worker online</span>
    {% endif %}
''', '')
edit("templates/dashboard.html",
'''        <div class="stat-label">PS5 workers online</div>
        <strong>{{ ps5_workers }}</strong>
        <small>{% if ps5_workers > 0 %}Ready for decrypt, encrypt, and sign jobs.{% else %}Connect a console to use save operations.{% endif %}</small>''',
'''        <div class="stat-label">Local tools</div>
        <strong>Ready</strong>
        <small>Works without a console or worker.</small>''')
edit("templates/dashboard.html",
'''{% if ps5_workers == 0 %}
<div class="setup-callout">
    <div>
        <h3>Connect your PS5 to unlock save operations</h3>
        <p>Create a worker key, put it in <code>/data/garlic/config.ini</code> on your console, and load <code>garlic-worker-ps5.elf</code> through elfldr. The worker then appears here automatically.</p>
    </div>
    <a class="btn" href="{{ url_for('contribute.contribute') }}">Set up PS5 worker</a>
</div>
{% endif %}

''', '')
edit("templates/dashboard.html",
'''    {% if ps5_workers > 0 %}
    <a class="quick-card" href="{{ url_for('decrypt.decrypt') }}">
        <strong>Decrypt a save</strong>
        <span>Upload an encrypted PS5 save and get editable files.</span>
    </a>
    <a class="quick-card" href="{{ url_for('encrypt.encrypt') }}">
        <strong>Encrypt &amp; resign</strong>
        <span>Repackage edited files and sign for your account.</span>
    </a>
    <a class="quick-card" href="{{ url_for('createsave.createsave') }}">
        <strong>Create a save</strong>
        <span>Build a new PS5 save from raw files.</span>
    </a>
    {% else %}
    <div class="quick-card is-locked">
        <strong>Decrypt a save</strong>
        <span>Locked until a PS5 worker is online.</span>
    </div>
    <div class="quick-card is-locked">
        <strong>Encrypt &amp; resign</strong>
        <span>Locked until a PS5 worker is online.</span>
    </div>
    <div class="quick-card is-locked">
        <strong>Create a save</strong>
        <span>Locked until a PS5 worker is online.</span>
    </div>
    {% endif %}
''',
'''    <a class="quick-card" href="{{ url_for('decrypt.decrypt') }}">
        <strong>Decrypt a save</strong>
        <span>Upload an encrypted PS5 save and get editable files.</span>
    </a>
    <a class="quick-card" href="{{ url_for('encrypt.encrypt') }}">
        <strong>Encrypt &amp; resign</strong>
        <span>Repackage edited files and sign for your account.</span>
    </a>
    <a class="quick-card" href="{{ url_for('createsave.createsave') }}">
        <strong>Create a save</strong>
        <span>Build a new PS5 save from raw files.</span>
    </a>
''')
edit("templates/dashboard.html",
     'Add the PSN Account ID that owns the save. The worker signs output for this account.',
     'Add the PSN Account ID that owns the save.')

edit("templates/createsave.html",
'''    {% if ps5_workers_online %}
    <label class="checkbox-label">
        <input type="checkbox" name="platform" value="ps5"> PS5 save
    </label>
    {% endif %}
''',
'''    <label class="checkbox-label">
        <input type="checkbox" name="platform" value="ps5"> PS5 save
    </label>
''')

p = ROOT / "templates/landing.html"
t = p.read_text(encoding="utf-8")
t = t.replace('<aside class="js-hero-visual" aria-label="PS5 worker status">',
              '<aside class="js-hero-visual" aria-label="Local tools status">')
old = '''                    <span class="label">PS5 WORKER STATUS</span>
                    {% if ps5_workers > 0 %}
                    <span class="js-state online"><span class="dot"></span> {{ ps5_workers }} online</span>
                    {% else %}
                    <span class="js-state offline"><span class="dot"></span> offline</span>
                    {% endif %}'''
new = '''                    <span class="label">LOCAL TOOLS</span>
                    <span class="js-state online"><span class="dot"></span> ready</span>'''
if old in t:
    t = t.replace(old, new, 1)
t = t.replace('<span>{% if ps5_workers > 0 %}Ready to receive save jobs.{% else %}Not connected yet. Add a worker to begin.{% endif %}</span>',
              '<span>Ready. Local tools run on this computer, no worker needed.</span>')
t = t.replace('<div class="js-stat"><strong>{{ ps5_workers }}</strong><span>PS5 workers online</span></div>', '')
t = re.sub(r'\s*\{% if ps5_workers > 0 %\}\s*<p class="js-status-note">Your save files.*?</div>\s*\{% endif %\}', '', t, count=1, flags=re.S)
t = t.replace('<span class="tag">Needs PS5 worker</span>', '<span class="tag">PS5 save file</span>')
t = t.replace('<p>This fork does not include a hosted worker pool. Decrypt, encrypt, and resign need a jailbroken PS5 with a compatible firmware and the open-source <a href="https://github.com/earthonion/garlic-worker" target="_blank" rel="noopener">garlic-worker</a>. Everything marked "works without a console" runs in your browser.</p>',
              '<p>Local tools and save editors run on your computer with no worker and no account. The console-only steps (decrypt, encrypt, resign and create a PS5 save) need a PS5 worker on a jailbroken console with compatible firmware and the open-source <a href="https://github.com/earthonion/garlic-worker" target="_blank" rel="noopener">garlic-worker</a>.</p>')
p.write_text(t, encoding="utf-8")
print("edited: templates/landing.html")

for rel in ("routes/decrypt.py", "routes/encrypt.py", "routes/resign.py", "routes/createsave.py", "routes/reregion.py"):
    p = ROOT / rel
    t = p.read_text(encoding="utf-8")
    t2 = t.replace('"PS5 saves not currently supported!"',
                   '"This console step needs a PS5 worker. Local save tools work without one."')
    if t2 != t:
        p.write_text(t2, encoding="utf-8")
        print("edited:", rel)
print("NO_WORKER_UI_DONE")

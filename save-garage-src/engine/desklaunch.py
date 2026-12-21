"""Open the local editor in a desktop app window (Edge, Chrome, Chromium or Brave app mode).
The window talks only to the local server on this computer. No internet page is loaded.
Also starts the local Josiah Saves desktop app when Save Garage needs it for sign-in."""
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

APP_TITLE = 'JOSIAH SAVE EDITOR'
JOSIAH_HOST = '127.0.0.1'
JOSIAH_PORT = 47321


def _profile_dir():
    base = os.environ.get('LOCALAPPDATA') or os.environ.get('XDG_DATA_HOME') or str(Path.home() / '.local' / 'share')
    p = Path(base) / 'JosiahSaveEditor' / 'window'
    try:
        p.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    return str(p)


def _env():
    env = os.environ.copy()
    if sys.platform.startswith('linux') and getattr(sys, 'frozen', False):
        orig = env.get('LD_LIBRARY_PATH_ORIG')
        if orig:
            env['LD_LIBRARY_PATH'] = orig
        else:
            env.pop('LD_LIBRARY_PATH', None)
    return env


def _browser_exes():
    if os.name == 'nt':
        roots = [os.environ.get('ProgramFiles', r'C:\Program Files'),
                 os.environ.get('ProgramFiles(x86)', r'C:\Program Files (x86)'),
                 os.environ.get('LOCALAPPDATA', '')]
        rel = [r'Microsoft\Edge\Application\msedge.exe',
               r'Google\Chrome\Application\chrome.exe',
               r'BraveSoftware\Brave-Browser\Application\brave.exe']
        return [os.path.join(r, x) for r in roots if r for x in rel if os.path.isfile(os.path.join(r, x))]
    if sys.platform == 'darwin':
        apps = [('Google Chrome', 'Google Chrome'), ('Microsoft Edge', 'Microsoft Edge'),
                ('Brave Browser', 'Brave Browser'), ('Chromium', 'Chromium'), ('Vivaldi', 'Vivaldi')]
        out = []
        for base in ('/Applications', os.path.expanduser('~/Applications')):
            for name, exe in apps:
                p = os.path.join(base, name + '.app', 'Contents', 'MacOS', exe)
                if os.path.isfile(p):
                    out.append(p)
        return out
    out = []
    for name in ('chromium', 'chromium-browser', 'google-chrome', 'google-chrome-stable',
                 'microsoft-edge', 'microsoft-edge-stable', 'brave-browser'):
        p = shutil.which(name)
        if p:
            out.append(p)
    return out


def _port_open(host, port, timeout=0.6):
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _josiah_apps():
    """Installed Josiah Saves desktop apps, in the places the installers use."""
    out = []
    if os.name == 'nt':
        roots = [os.environ.get('LOCALAPPDATA', ''), os.environ.get('ProgramFiles', ''),
                 os.environ.get('ProgramFiles(x86)', '')]
        for root in roots:
            if not root:
                continue
            for rel in (r'Programs\JosiahSaves\JosiahSaves.exe', r'JosiahSaves\JosiahSaves.exe',
                        r'Josiah Saves\Josiah Saves.exe'):
                p = os.path.join(root, rel)
                if os.path.isfile(p):
                    out.append(p)
        return out
    if sys.platform == 'darwin':
        for base in ('/Applications', os.path.expanduser('~/Applications')):
            for name in ('JosiahSaves.app', 'Josiah Saves.app'):
                p = os.path.join(base, name)
                if os.path.isdir(p):
                    out.append(p)
        return out
    for name in ('josiahsaves', 'JosiahSaves', 'josiah-saves'):
        p = shutil.which(name)
        if p:
            out.append(p)
    for p in (str(Path.home() / '.local' / 'bin' / 'josiahsaves'), '/usr/local/bin/josiahsaves',
              '/opt/josiahsaves/josiahsaves', '/usr/bin/josiahsaves'):
        if os.path.isfile(p) and os.access(p, os.X_OK):
            out.append(p)
    return out


def ensure_josiah(timeout=20):
    """Start Josiah Saves if the local server is not running yet. Return True when it answers."""
    if _port_open(JOSIAH_HOST, JOSIAH_PORT):
        return True
    for app in _josiah_apps():
        try:
            kw = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=_env())
            if app.endswith('.app'):
                subprocess.Popen(['open', '-a', app], **kw)
            else:
                if os.name == 'nt':
                    kw['creationflags'] = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
                else:
                    kw['close_fds'] = True
                subprocess.Popen([app], **kw)
        except Exception:
            continue
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if _port_open(JOSIAH_HOST, JOSIAH_PORT):
                return True
            time.sleep(0.4)
        return False
    return False


def open_window(url):
    """Start a chromeless app window for url. Return True when a window process started."""
    try:
        from urllib.parse import urlparse
        parsed = urlparse(url)
        if parsed.hostname in ('127.0.0.1', 'localhost') and parsed.port == JOSIAH_PORT:
            ensure_josiah()
    except Exception:
        pass
    profile = _profile_dir()
    env = _env()
    for exe in _browser_exes():
        args = [exe, '--app=' + url, '--window-size=1280,880', '--user-data-dir=' + profile,
                '--no-first-run', '--no-default-browser-check', '--disable-features=Translate']
        try:
            kw = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
            if os.name == 'nt':
                kw['creationflags'] = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
            else:
                kw['close_fds'] = True
            subprocess.Popen(args, **kw)
            return True
        except Exception:
            continue
    return False

#!/usr/bin/env python3
"""Josiah Saves desktop launcher.

Starts the local Josiah Saves server and opens the interface in a native window
(WebView2 on Windows, WKWebView on macOS, Qt WebEngine on Linux).

Run with --server to use it without a window, or --browser to use the default
browser instead of a native window.
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import os
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
import traceback
import webbrowser
from pathlib import Path

APP_NAME = "JosiahSaves"
APP_DISPLAY_NAME = "Josiah Saves"
DEFAULT_PORT = 47321
PORT_SEARCH_LIMIT = 60
WINDOW_TITLE = "JOSIAH SAVES — PS5 save studio"

logger = logging.getLogger("josiahsaves.desktop")


def resource_dir() -> Path:
    """Directory that holds bundled resources (templates, static, titles.db)."""
    bundle = getattr(sys, "_MEIPASS", None)
    if getattr(sys, "frozen", False) and bundle:
        return Path(bundle)
    return Path(__file__).resolve().parent


def default_data_dir() -> Path:
    """Writable per-user data directory for this operating system."""
    if sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    elif os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share"))
    return base / APP_NAME


def setup_logging(data_dir: Path, stream: bool) -> None:
    handlers: list[logging.Handler] = []
    try:
        handlers.append(logging.FileHandler(data_dir / "josiahsaves.log", encoding="utf-8"))
    except OSError:
        pass
    if stream:
        handlers.append(logging.StreamHandler())
    if not handlers:
        handlers.append(logging.NullHandler())
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=handlers,
        force=True,
    )


def ensure_env_file(data_dir: Path) -> Path:
    """Create a first-run .env with stable secrets. Never overwrites a user file."""
    env_path = data_dir / ".env"
    if not env_path.exists():
        env_path.write_text(
            "SECRET_KEY={}\n"
            "WORKER_SIGNING_KEY={}\n"
            "DATABASE_PATH=josiahsaves.db\n".format(
                secrets.token_hex(32), secrets.token_hex(32)
            ),
            encoding="utf-8",
        )
        try:
            os.chmod(env_path, 0o600)
        except OSError:
            pass
    return env_path


def read_env_value(env_path: Path, key: str) -> str:
    try:
        from dotenv import dotenv_values

        return str(dotenv_values(env_path).get(key) or "").strip()
    except Exception:
        return ""


def ensure_titles_db(data_dir: Path, resources: Path) -> Path:
    """Copy the bundled title database to the data folder on first run."""
    target = data_dir / "titles.db"
    source = resources / "titles.db"
    if not target.exists() and source.exists() and source.resolve() != target.resolve():
        try:
            shutil.copy2(source, target)
        except OSError:
            logger.exception("Could not copy title database")
    return target


def port_available(port: int, host: str = "0.0.0.0") -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind((host, port))
        except OSError:
            return False
    return True


def choose_port(requested: int | None) -> int:
    if requested:
        if not port_available(requested):
            raise SystemExit(
                f"Port {requested} is already in use. Stop the other program or choose another port with --port."
            )
        return requested
    for port in range(DEFAULT_PORT, DEFAULT_PORT + PORT_SEARCH_LIMIT):
        if port_available(port):
            return port
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("0.0.0.0", 0))
        return int(sock.getsockname()[1])


def detect_lan_ip() -> str:
    """Best-effort LAN IPv4 address for the PS5 worker connection."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.settimeout(0.5)
            sock.connect(("8.8.8.8", 80))
            ip = sock.getsockname()[0]
            if ip and not ip.startswith("127."):
                return ip
    except OSError:
        pass
    try:
        ip = socket.gethostbyname(socket.gethostname())
        if ip and not ip.startswith("127."):
            return ip
    except OSError:
        pass
    return "127.0.0.1"


def load_env_file(env_path: Path, data_dir: Path) -> None:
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
    titles_db = ensure_titles_db(data_dir, resources)
    worker_host = read_env_value(env_path, "WORKER_SERVER_HOST") or detect_lan_ip()

    os.environ["PORT"] = str(port)
    os.environ["WORKER_SERVER_HOST"] = worker_host
    os.environ["WORKER_SERVER_PORT"] = str(port)
    os.environ["TITLES_DB_PATH"] = str(titles_db)
    os.environ["JOSIAHSAVES_DATA_DIR"] = str(data_dir)
    os.environ.setdefault("PS5_WORKERS_ENABLED", "1")
    os.environ.setdefault("DIRECT_FILE_DOWNLOAD", "1")
    return env_path


class ServerThread(threading.Thread):
    """Runs the Quart app with Hypercorn in a background thread."""

    def __init__(self, port: int):
        super().__init__(name="josiahsaves-server", daemon=True)
        self.port = port
        self.error: BaseException | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._stop_event: asyncio.Event | None = None

    def run(self) -> None:
        try:
            asyncio.run(self._serve())
        except BaseException as exc:  # keep the error for the main thread
            self.error = exc
            logger.error("Server stopped with an error: %s", exc)
            logger.error(traceback.format_exc())

    async def _serve(self) -> None:
        from app import create_app
        from hypercorn.asyncio import serve
        from hypercorn.config import Config

        application = create_app()
        self._loop = asyncio.get_running_loop()
        self._stop_event = asyncio.Event()

        config = Config()
        config.bind = [f"0.0.0.0:{self.port}"]
        config.accesslog = None
        config.errorlog = None

        await serve(application, config, shutdown_trigger=self._stop_event.wait)

    def stop(self) -> None:
        if self._loop and self._stop_event and not self._stop_event.is_set():
            try:
                self._loop.call_soon_threadsafe(self._stop_event.set)
            except RuntimeError:
                pass
        if self.is_alive():
            self.join(timeout=6)


def wait_for_server(server: ServerThread, timeout: float = 45.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if server.error is not None:
            raise RuntimeError(f"Local server failed: {server.error}") from server.error
        if not server.is_alive():
            raise RuntimeError("Local server stopped during startup")
        try:
            with socket.create_connection(("127.0.0.1", server.port), timeout=0.3):
                return
        except OSError:
            time.sleep(0.15)
    raise RuntimeError("Timed out while waiting for the local server")


def wait_while_running(server: ServerThread) -> None:
    try:
        while server.is_alive():
            server.join(timeout=0.5)
    except KeyboardInterrupt:
        pass


def open_browser(url: str) -> None:
    try:
        webbrowser.open(url, new=1)
    except Exception:
        logger.exception("Could not open the default browser")


def find_chromium_browser() -> str | None:
    """Find a Chromium-based browser that can open a standalone app window."""
    if os.name == "nt":
        roots = [
            os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"),
            os.environ.get("PROGRAMFILES", r"C:\Program Files"),
            os.environ.get("LOCALAPPDATA", ""),
        ]
        rels = [
            r"Microsoft\Edge\Application\msedge.exe",
            r"Google\Chrome\Application\chrome.exe",
            r"BraveSoftware\Brave-Browser\Application\brave.exe",
        ]
        for root in roots:
            if not root:
                continue
            for rel in rels:
                candidate = Path(root) / rel
                if candidate.is_file():
                    return str(candidate)
        return None

    if sys.platform == "darwin":
        apps = [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
        ]
        for candidate in apps:
            if Path(candidate).is_file():
                return candidate
        return None

    for name in (
        "google-chrome",
        "google-chrome-stable",
        "chromium",
        "chromium-browser",
        "microsoft-edge",
        "microsoft-edge-stable",
        "brave-browser",
    ):
        found = shutil.which(name)
        if found:
            return found
    return None


def open_app_window(url: str, data_dir: Path, server: ServerThread) -> bool:
    """Open a chromeless browser app window. Returns False when no browser can start."""
    browser = find_chromium_browser()
    if not browser:
        return False

    profile_dir = data_dir / "browser-profile"
    profile_dir.mkdir(parents=True, exist_ok=True)
    command = [
        browser,
        f"--app={url}",
        f"--user-data-dir={profile_dir}",
        "--window-size=1360,900",
        "--no-first-run",
        "--no-default-browser-check",
    ]
    if sys.platform.startswith("linux"):
        command.append("--class=JosiahSaves")

    kwargs: dict = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    if os.name == "nt":
        kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)

    try:
        process = subprocess.Popen(command, **kwargs)
    except OSError:
        logger.exception("Could not start the app window with %s", browser)
        return False

    logger.info("Opened app window with %s", browser)
    try:
        while (server is None or server.is_alive()) and process.poll() is None:
            time.sleep(0.4)
    except KeyboardInterrupt:
        pass
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
    return True


def launch_window(url: str, data_dir: Path, server: ServerThread) -> None:
    # Windows uses WebView2 and macOS uses WKWebView through pywebview.
    # Linux uses a standalone Chromium app window, with the default browser as fallback.
    if not sys.platform.startswith("linux"):
        try:
            import webview

            try:
                webview.create_window(
                    WINDOW_TITLE,
                    url,
                    width=1360,
                    height=900,
                    min_size=(980, 680),
                    background_color="#eef2f8",
                )
                webview.start(
                    debug=False,
                    private_mode=False,
                    storage_path=str(data_dir / "webview"),
                )
                return
            except Exception:
                logger.exception("Native window failed; trying a browser app window")
        except Exception:
            logger.exception("pywebview is not available; trying a browser app window")

    if open_app_window(url, data_dir, server):
        return

    logger.info("No app-window browser found; opening the default browser")
    open_browser(url)
    if server is not None:
        wait_while_running(server)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="JosiahSaves",
        description="Josiah Saves desktop app — a PS5-only save toolkit.",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=0,
        help=f"Local port for the built-in server (default: first free port from {DEFAULT_PORT}).",
    )
    parser.add_argument(
        "--data-dir",
        default="",
        help="Folder for the database, config, title database, and workspace.",
    )
    parser.add_argument(
        "--server",
        action="store_true",
        help="Run the local server without opening a window (useful for servers and tests).",
    )
    parser.add_argument(
        "--browser",
        action="store_true",
        help="Open Josiah Saves in the default browser instead of a native window.",
    )
    parser.add_argument("--version", action="store_true", help="Print the app version and exit.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.version:
        print("Josiah Saves desktop 1.3.0")
        return 0

    data_dir = (
        Path(args.data_dir).expanduser().resolve()
        if args.data_dir
        else default_data_dir()
    )
    data_dir.mkdir(parents=True, exist_ok=True)
    resources = resource_dir()

    # The server uses relative paths (database, workspace, .env). Keep them in
    # the writable data folder so packaged apps work from read-only bundles.
    os.chdir(data_dir)
    setup_logging(data_dir, stream=args.server or args.browser)

    try:
        if not args.port and not args.server and server_responding(DEFAULT_PORT):
            existing_url = f"http://127.0.0.1:{DEFAULT_PORT}/"
            logger.info("Josiah Saves is already running at %s", existing_url)
            launch_window(existing_url, data_dir, None)
            return 0
        port = choose_port(args.port)
        env_path = prepare_environment(data_dir, resources, port)
        worker_host = os.environ["WORKER_SERVER_HOST"]

        server = ServerThread(port)
        server.start()
        wait_for_server(server)
    except Exception as exc:
        logger.error("Startup failed: %s", exc)
        logger.error(traceback.format_exc())
        if not (args.server or args.browser):
            try:
                import webview

                webview.create_window(
                    "JOSIAH SAVES — startup error",
                    html=f"<html><body style='font-family:Inter,sans-serif;padding:2rem;background:#eef2f8;color:#0a1424'>"
                    f"<h2>Josiah Saves could not start</h2><p>{exc}</p>"
                    f"<p>Log file: <code>{data_dir / 'josiahsaves.log'}</code></p></body></html>",
                )
                webview.start()
            except Exception:
                pass
        else:
            print(f"Josiah Saves could not start: {exc}", file=sys.stderr)
        return 1

    url = f"http://127.0.0.1:{port}/"
    logger.info("Josiah Saves is running at %s", url)
    logger.info("Data folder: %s", data_dir)
    logger.info("Config file: %s", env_path)
    logger.info("PS5 worker address: %s:%s", worker_host, port)

    try:
        if args.server:
            print(f"Josiah Saves server: {url}")
            print(f"Data folder: {data_dir}")
            print(f"PS5 worker address: {worker_host}:{port}")
            print("Press Ctrl+C to stop.")
            wait_while_running(server)
        elif args.browser:
            open_browser(url)
            wait_while_running(server)
        else:
            launch_window(url, data_dir, server)
    finally:
        server.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

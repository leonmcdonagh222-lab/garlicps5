# Building Josiah Saves desktop installers

Users install Josiah Saves from a normal setup file. The installers include the app and its runtime, so users do not install Python or run terminal commands.

The build itself uses Python on the build machine. PyInstaller packages the local server and the desktop launcher into one executable. Installer tools then wrap that executable:

| System | App file | Installer file | Tool |
| --- | --- | --- | --- |
| Windows 10/11 x64 | `JosiahSaves.exe` | `JosiahSaves-Setup-1.1.0.exe` | NSIS |
| macOS Apple Silicon | `JosiahSaves.app` | `JosiahSaves-1.1.0-macOS-AppleSilicon.dmg` | hdiutil |
| macOS Intel | `JosiahSaves.app` | `JosiahSaves-1.1.0-macOS-Intel.dmg` | hdiutil |
| Linux x86_64 | `JosiahSaves` | `.deb`, `.AppImage`, `.tar.gz` | dpkg-deb, appimagetool |

PyInstaller does not cross-compile. Build Windows on Windows, macOS on macOS, and Linux on Linux. The included GitHub Actions workflow does this for you.

## GitHub Actions (recommended)

The workflow at `.github/workflows/build-desktop.yml` runs on:

- `windows-latest` for Windows 10/11 x64
- `macos-15` for Apple Silicon
- `macos-15-intel` for Intel Macs
- `ubuntu-22.04` for Linux x86_64

It builds the title database, runs PyInstaller, starts the built app in `--server` mode, checks the home page and PS5 title lookup over HTTP, builds the installers, and uploads artifacts. Start it from **Actions → Build desktop installers → Run workflow**, or push a tag such as `v1.1.0`.

Artifacts:

- `JosiahSaves-Windows`: `JosiahSaves-Setup-1.1.0.exe`
- `JosiahSaves-macOS-AppleSilicon`: `JosiahSaves-1.1.0-macOS-AppleSilicon.dmg`
- `JosiahSaves-macOS-Intel`: `JosiahSaves-1.1.0-macOS-Intel.dmg`
- `JosiahSaves-Linux`: `.deb`, `.AppImage`, `.tar.gz`, and `SHA256SUMS.txt`

## Manual build

Common steps on every OS:

```bash
python -m venv .venv
. .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-desktop.txt
python sync_titles.py
pyinstaller packaging/josiahsaves.spec --noconfirm
```

### Windows 10/11

Build on Windows with Python 3.12 x64. The native window uses the Edge WebView2 runtime that ships with Windows 10/11. If WebView2 is missing, the app falls back to an Edge or Chrome app window, then to the default browser.

```powershell
pyinstaller packaging\josiahsaves.spec --noconfirm
choco install nsis -y
New-Item -ItemType Directory -Force release | Out-Null
& "C:\Program Files (x86)\NSIS\makensis.exe" packaging\windows-installer.nsi
```

Result: `release\JosiahSaves-Setup-1.1.0.exe`.

The installer is per-user. It installs to `%LOCALAPPDATA%\Programs\JosiahSaves`, creates Start Menu and desktop shortcuts named **Josiah Saves**, and adds an entry in Apps and Features. It does not need administrator access.

### macOS 11+

Build on the matching CPU type: Apple Silicon for `.app` on Apple Silicon, Intel for `.app` on Intel.

```bash
pyinstaller packaging/josiahsaves.spec --noconfirm
codesign --force --deep --sign - dist/JosiahSaves.app
mkdir -p release dmg
cp -R dist/JosiahSaves.app dmg/
ln -s /Applications dmg/Applications
hdiutil create -volname "Josiah Saves" -srcfolder dmg -ov -format UDZO \
  release/JosiahSaves-1.1.0-macOS-AppleSilicon.dmg
```

Change the file name to `Intel` when building on an Intel Mac.

The app is ad-hoc signed only. On first launch, right-click and choose **Open**, or remove the quarantine flag:

```bash
xattr -dr com.apple.quarantine /Applications/JosiahSaves.app
```

For public distribution, sign with an Apple Developer ID and notarize the app. That needs your own certificate and Apple credentials.

### Linux x86_64

Build on Ubuntu 22.04 or a similar distro. Python must include its shared library (`libpython3.12.so`). Python from python.org or a standalone Python works. Some minimal distro packages do not include this library; PyInstaller then reports `Python shared library (...) was not found`.

```bash
pyinstaller packaging/josiahsaves.spec --noconfirm
bash scripts/build-linux-packages.sh dist/JosiahSaves 1.1.0
```

Results in `release/`:

- `JosiahSaves_1.1.0_amd64.deb` — Debian/Ubuntu package with menu entry and icon.
- `JosiahSaves-1.1.0-x86_64.AppImage` — one-file app for most distros.
- `JosiahSaves-Linux-x86_64.tar.gz` — portable folder with `install.sh` and `uninstall.sh`.
- `SHA256SUMS.txt`.

The packaged Linux app needs a Chromium-based browser for its app window: Chrome, Chromium, Edge, or Brave. Without one, it opens the default browser. The `.deb` recommends one of these browsers.

## Runtime behavior

- The app picks the first free port from `47321`. Override it with `--port`.
- On first run it creates a data folder and a random-secret `.env`:
  - Windows: `%LOCALAPPDATA%\JosiahSaves`
  - macOS: `~/Library/Application Support/JosiahSaves`
  - Linux: `~/.local/share/JosiahSaves` or `$XDG_DATA_HOME/JosiahSaves`
- It copies `titles.db` there, then creates the database and workspace there. Packaged apps keep working when their install folder is read-only.
- The desktop server listens on `0.0.0.0` so a PS5 worker can connect on the local network. The window opens `http://127.0.0.1:<port>/`.
- To force a worker address, edit `WORKER_SERVER_HOST` in the data folder's `.env`. The worker port follows the current app port.

Useful switches for testing:

```bash
JosiahSaves --server          # local server only, prints URL and worker address
JosiahSaves --browser         # default browser instead of an app window
JosiahSaves --port 5000       # fixed port
JosiahSaves --data-dir PATH   # custom data folder
JosiahSaves --version
```

`--server` is what the CI smoke tests use. It does not need a display server.

## Known limits

- Builds are unsigned. SmartScreen and Gatekeeper will warn until you sign them with your own certificates.
- Windows and macOS installers must be built on Windows and macOS. They cannot be built on Linux.
- The Linux AppImage needs FUSE on some older systems. Use `--appimage-extract-and-run`, the `.deb`, or the tar.gz installer if needed.
- Save decrypt, encrypt, and sign still need a compatible jailbroken PS5 running `garlic-worker-ps5.elf`.
- The app binds to the local network for the worker. Do not run it on a public or untrusted network without a firewall.

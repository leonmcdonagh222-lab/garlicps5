# GarlicPS5

A PS5-only save toolkit that installs like a normal desktop app on **Windows 10/11, macOS, and Linux**. You do not install Python, open a terminal, or start a web server. Download one file, install it, and open GarlicPS5 from your desktop or applications menu.

GarlicPS5 is an unofficial custom version of the open-source [GarlicSaves](https://github.com/earthonion/HTOS-web) project. It decrypts, encrypts, resigns, creates, and inspects PS5 save files. Save decrypt, encrypt, and sign run on your own compatible jailbroken PS5 through the open-source `garlic-worker` payload.

This is an unofficial fork. It is not affiliated with GarlicSaves, earthonion, Sony, or PlayStation.

## Install

| System | Installer | What to do |  |
| --- | --- | --- | --- |
| Windows 10/11 (x64) | `GarlicPS5-Setup-1.0.0.exe` | Double-click, then follow the install wizard. It installs for your user account and adds a Start Menu and desktop shortcut. |  |
| macOS 11+ Apple Silicon | `GarlicPS5-1.0.0-macOS-AppleSilicon.dmg` | Open the disk image, drag GarlicPS5 to Applications, then open it. |  |
| macOS 11+ Intel | `GarlicPS5-1.0.0-macOS-Intel.dmg` | Open the disk image, drag GarlicPS5 to Applications, then open it. |  |
| Linux (Debian/Ubuntu) | `GarlicPS5_1.0.0_amd64.deb` | Double-click to install with your software app, or run `sudo apt install ./GarlicPS5_1.0.0_amd64.deb`. |  |
| Linux (any distro) | `GarlicPS5-1.0.0-x86_64.AppImage` | Make it executable and double-click. If your system has no FUSE, run it with `--appimage-extract-and-run`. |  |
| Linux (no package tools) | `GarlicPS5-Linux-x86_64.tar.gz` | Extract, then run `./install.sh` once. It installs for your user only and adds a menu entry. Run `./uninstall.sh` to remove it. |  |

Linux packages are ready in [release/](release/) with checksums in [release/SHA256SUMS.txt](release/SHA256SUMS.txt).

- [GarlicPS5_1.0.0_amd64.deb](release/GarlicPS5_1.0.0_amd64.deb)
- [GarlicPS5-1.0.0-x86_64.AppImage](release/GarlicPS5-1.0.0-x86_64.AppImage)
- [GarlicPS5-Linux-x86_64.tar.gz](release/GarlicPS5-Linux-x86_64.tar.gz)

Windows and macOS installers are built by the included GitHub Actions workflow on real Windows and macOS machines. Push this project to GitHub, open **Actions → Build desktop installers → Run workflow**, and download the setup file or disk image from the run. The workflow also builds the Linux packages. See [BUILDING-DESKTOP.md](BUILDING-DESKTOP.md) for details.

The builds are not signed with a paid certificate. Windows SmartScreen may warn you. On macOS, right-click GarlicPS5 and choose **Open** the first time.

## How the app runs

- The installed app starts its own local server and opens the interface in a window.
- On Windows, the window uses the built-in WebView2 runtime from Edge.
- On macOS, the window uses the built-in WKWebView.
- On Linux, the app opens a standalone Chrome, Chromium, Edge, or Brave window. If none is installed, the default browser opens. The `.deb` recommends a Chromium browser.
- Closing the window stops the local server.
- The app listens on your local network so a PS5 worker can reach it. On Windows, allow **Private networks** if the firewall asks. Only use it on a network you trust.

No Python installation is needed by the user. The installer contains the app and its runtime.

## Features

| Feature | Needs PS5 worker? | Notes |
| --- | --- | --- |
| Decrypt PS5 saves | Yes | Upload an encrypted PS5 save; optional second-layer game decryption. |
| Encrypt and resign | Yes | Upload edited files; repackage and sign for a PSN account profile. |
| Resign | Yes | Re-sign an encrypted save for another account profile. |
| Create Save | Yes | Build a new encrypted PS5 save from raw files and `sce_sys`. |
| Save DB | No for browsing | Community saves; encrypting an entry needs a worker. |
| param.sfo Viewer | No | Parses a `param.sfo` or ZIP in the browser. Files are not uploaded. |
| PS5 Title ID Lookup | No | PS5 only (PPSA IDs). |
| PS5 Update Lookup | No | Version XML / package URL lookup. |
| Error Code Lookup | No | PS5 error codes. |
| UE4/UE5 Save Editor | No | Edit decrypted Unreal Engine saves in the browser. |

## Connect a PS5 worker

1. Open GarlicPS5 and create an account.
2. Open **PS5 Worker** in the sidebar. If no worker is online, the dashboard also shows a setup button.
3. Generate a worker key. Copy the key and the generated `config.ini`.
4. On the PS5, over FTP, create `/data/garlic/` and save the config as `/data/garlic/config.ini`.
   The app fills in `serverHost` with your computer's LAN IP and `serverPort` with its server port. If the address is wrong, edit `WORKER_SERVER_HOST` in the `.env` file inside the data folder, restart the app, and generate the config again.
5. Download `garlic-worker-ps5.elf` from the [garlic-worker releases](https://github.com/earthonion/garlic-worker/releases).
6. Load elfldr on the PS5 (port 9021), then send the worker from your PC:

   ```bash
   cat garlic-worker-ps5.elf | nc -w 2 <PS5_IP> 9021
   ```

7. Wait for the next poll. The sidebar should show `PS5 workers online`.

The worker needs plain HTTP access to this server. Do not put a TLS-only proxy in front of the worker endpoint unless the worker supports it.

## Account profiles

Save signing needs a 16-character PSN Account ID. Add it on the dashboard under **PS5 Account Profiles**. You can read your current Account ID from Garlic SaveMgr or GarlicTransfer on the PS5. If a save reports that it belongs to a different user, use **Swap Endian** on the profile.

## App data and settings

The app creates a data folder on first run:

- Windows: `%LOCALAPPDATA%\GarlicPS5`
- macOS: `~/Library/Application Support/GarlicPS5`
- Linux: `~/.local/share/GarlicPS5` or `$XDG_DATA_HOME/GarlicPS5`

It holds the database, `.env`, `titles.db`, `garlicps5.log`, and the `workspace` folder. The app uses the first free port from `47321`.

## For developers

Build and source instructions are in [BUILDING-DESKTOP.md](BUILDING-DESKTOP.md). The project layout is:

```
desktop.py               Desktop launcher: local server, window, data folder
packaging/               PyInstaller spec, app icons, Windows NSIS script, Linux files
scripts/                 Source launch shortcuts and Linux package builder
.github/workflows/       Builds Windows, macOS, and Linux installers
release/                 Built Linux packages and checksums
app.py                   Quart app factory and entry point
routes/                  Web pages and worker API
services/                Background jobs, workers, titles, file helpers
templates/               Jinja templates (custom PS5 theme)
static/ps5.css           GarlicPS5 theme overrides
```

## Safety and license

Modified saves can corrupt progress, and save editing may break game or platform rules. Keep an untouched backup of every original save. Read the in-app disclaimer before using save operations.

The project is distributed under **GPL-3.0**. Upstream credit and change notes are in [NOTICE](NOTICE).

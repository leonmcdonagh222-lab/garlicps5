#!/usr/bin/env bash
# Build Linux installer files from a PyInstaller binary.
# Usage: scripts/build-linux-packages.sh [path-to-GarlicPS5] [version]
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT"

BIN="${1:-dist/GarlicPS5}"
VERSION="${2:-1.0.0}"
OUT="$ROOT/release"
TOOL_URL="https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage"

if [ ! -x "$BIN" ]; then
    echo "Missing executable: $BIN" >&2
    exit 1
fi

mkdir -p "$OUT"
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

# ── Shared files ──────────────────────────────────────────────────────────
install -m 755 "$BIN" "$WORK/GarlicPS5"
install -m 755 packaging/linux/install.sh "$WORK/install.sh"
install -m 755 packaging/linux/uninstall.sh "$WORK/uninstall.sh"
install -m 644 packaging/icon.png "$WORK/garlicps5.png"

# ── Portable archive with a one-step install script ───────────────────────
tar -C "$WORK" -czf "$OUT/GarlicPS5-Linux-x86_64.tar.gz" \
    GarlicPS5 install.sh uninstall.sh garlicps5.png

# ── Debian / Ubuntu package ───────────────────────────────────────────────
DEB="$WORK/deb"
mkdir -p "$DEB/DEBIAN" \
    "$DEB/usr/bin" \
    "$DEB/usr/share/applications" \
    "$DEB/usr/share/icons/hicolor/256x256/apps" \
    "$DEB/usr/share/doc/garlicps5"
install -m 755 "$BIN" "$DEB/usr/bin/GarlicPS5"
install -m 644 packaging/icon.png "$DEB/usr/share/icons/hicolor/256x256/apps/garlicps5.png"
install -m 644 packaging/linux/garlicps5.desktop "$DEB/usr/share/applications/garlicps5.desktop"
install -m 644 LICENSE "$DEB/usr/share/doc/garlicps5/copyright"
cat > "$DEB/DEBIAN/control" <<EOF
Package: garlicps5
Version: $VERSION
Section: utils
Priority: optional
Architecture: amd64
Maintainer: GarlicPS5 <noreply@localhost>
Installed-Size: $(du -sk "$DEB/usr" | cut -f1)
Depends: libc6 (>= 2.35)
Recommends: chromium | google-chrome-stable | microsoft-edge-stable | brave-browser, xdg-utils
Description: PS5-only save toolkit
 GarlicPS5 is an unofficial PS5-focused fork of the open-source
 GarlicSaves web app. Browser tools run locally. Save decrypt,
 encrypt, and sign need a compatible jailbroken PS5 worker.
EOF
dpkg-deb --build --root-owner-group "$DEB" "$OUT/GarlicPS5_${VERSION}_amd64.deb" >/dev/null

# ── AppImage ──────────────────────────────────────────────────────────────
APPDIR="$WORK/GarlicPS5.AppDir"
mkdir -p "$APPDIR/usr/bin" \
    "$APPDIR/usr/share/applications" \
    "$APPDIR/usr/share/icons/hicolor/256x256/apps"
install -m 755 "$BIN" "$APPDIR/usr/bin/GarlicPS5"
install -m 644 packaging/linux/garlicps5.desktop "$APPDIR/garlicps5.desktop"
install -m 644 packaging/icon.png "$APPDIR/garlicps5.png"
install -m 644 packaging/linux/garlicps5.desktop "$APPDIR/usr/share/applications/garlicps5.desktop"
install -m 644 packaging/icon.png "$APPDIR/usr/share/icons/hicolor/256x256/apps/garlicps5.png"
cat > "$APPDIR/AppRun" <<'EOF'
#!/bin/sh
HERE="$(dirname "$(readlink -f "$0")")"
exec "$HERE/usr/bin/GarlicPS5" "$@"
EOF
chmod 755 "$APPDIR/AppRun"

APPIMAGE_TOOL="$WORK/appimagetool"
if curl -fsSL --retry 2 "$TOOL_URL" -o "$APPIMAGE_TOOL"; then
    chmod 755 "$APPIMAGE_TOOL"
    if ARCH=x86_64 "$APPIMAGE_TOOL" --appimage-extract-and-run "$APPDIR" \
        "$OUT/GarlicPS5-${VERSION}-x86_64.AppImage" >/dev/null 2>&1; then
        chmod 755 "$OUT/GarlicPS5-${VERSION}-x86_64.AppImage"
    else
        echo "Warning: AppImage could not be built (AppImage tool failed)." >&2
        rm -f "$OUT/GarlicPS5-${VERSION}-x86_64.AppImage"
    fi
else
    echo "Warning: AppImage tool could not be downloaded; skipping AppImage." >&2
fi

# ── Checksums ─────────────────────────────────────────────────────────────
(
    cd "$OUT"
    shasum -a 256 GarlicPS5-Linux-x86_64.tar.gz "GarlicPS5_${VERSION}_amd64.deb" > SHA256SUMS.txt 2>/dev/null \
        || sha256sum GarlicPS5-Linux-x86_64.tar.gz "GarlicPS5_${VERSION}_amd64.deb" > SHA256SUMS.txt
    if [ -f "GarlicPS5-${VERSION}-x86_64.AppImage" ]; then
        if command -v sha256sum >/dev/null 2>&1; then
            sha256sum "GarlicPS5-${VERSION}-x86_64.AppImage" >> SHA256SUMS.txt
        else
            shasum -a 256 "GarlicPS5-${VERSION}-x86_64.AppImage" >> SHA256SUMS.txt
        fi
    fi
)

ls -lh "$OUT"/GarlicPS5*

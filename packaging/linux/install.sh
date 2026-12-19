#!/bin/sh
# Install GarlicPS5 for the current user. No root access is needed.
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PREFIX="${PREFIX:-$HOME/.local}"
BIN="$PREFIX/bin"
APPS="$PREFIX/share/applications"
ICONS="$PREFIX/share/icons/hicolor/256x256/apps"

mkdir -p "$BIN" "$APPS" "$ICONS"
cp "$HERE/GarlicPS5" "$BIN/GarlicPS5"
chmod 755 "$BIN/GarlicPS5"
cp "$HERE/garlicps5.png" "$ICONS/garlicps5.png"

cat > "$APPS/garlicps5.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=GarlicPS5
Comment=PS5 save toolkit
Exec=$BIN/GarlicPS5
Icon=garlicps5
Terminal=false
Categories=Utility;Game;
StartupWMClass=GarlicPS5
EOF

update-desktop-database "$APPS" >/dev/null 2>&1 || true
gtk-update-icon-cache "$PREFIX/share/icons/hicolor" >/dev/null 2>&1 || true

echo "GarlicPS5 is installed."
echo "Open it from your applications menu, or run: $BIN/GarlicPS5"

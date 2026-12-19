#!/bin/sh
# Install Josiah Saves for the current user. No root access is needed.
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PREFIX="${PREFIX:-$HOME/.local}"
BIN="$PREFIX/bin"
APPS="$PREFIX/share/applications"
ICONS="$PREFIX/share/icons/hicolor/256x256/apps"

mkdir -p "$BIN" "$APPS" "$ICONS"
cp "$HERE/JosiahSaves" "$BIN/JosiahSaves"
chmod 755 "$BIN/JosiahSaves"
cp "$HERE/josiahsaves.png" "$ICONS/josiahsaves.png"

cat > "$APPS/josiahsaves.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Josiah Saves
Comment=PS5 save toolkit
Exec=$BIN/JosiahSaves
Icon=josiahsaves
Terminal=false
Categories=Utility;Game;
StartupWMClass=JosiahSaves
EOF

update-desktop-database "$APPS" >/dev/null 2>&1 || true
gtk-update-icon-cache "$PREFIX/share/icons/hicolor" >/dev/null 2>&1 || true

echo "Josiah Saves is installed."
echo "Open it from your applications menu, or run: $BIN/JosiahSaves"

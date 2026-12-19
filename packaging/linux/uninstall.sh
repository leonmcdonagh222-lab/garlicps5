#!/bin/sh
# Remove GarlicPS5 from the current user's home folder.
set -eu
PREFIX="${PREFIX:-$HOME/.local}"
rm -f "$PREFIX/bin/GarlicPS5"
rm -f "$PREFIX/share/applications/garlicps5.desktop"
rm -f "$PREFIX/share/icons/hicolor/256x256/apps/garlicps5.png"
update-desktop-database "$PREFIX/share/applications" >/dev/null 2>&1 || true
gtk-update-icon-cache "$PREFIX/share/icons/hicolor" >/dev/null 2>&1 || true
echo "GarlicPS5 was removed. Your save data remains in ~/.local/share/GarlicPS5."

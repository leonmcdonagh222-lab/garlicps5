#!/bin/sh
# Remove Josiah Saves from the current user's home folder.
set -eu
PREFIX="${PREFIX:-$HOME/.local}"
rm -f "$PREFIX/bin/JosiahSaves"
rm -f "$PREFIX/share/applications/josiahsaves.desktop"
rm -f "$PREFIX/share/icons/hicolor/256x256/apps/josiahsaves.png"
update-desktop-database "$PREFIX/share/applications" >/dev/null 2>&1 || true
gtk-update-icon-cache "$PREFIX/share/icons/hicolor" >/dev/null 2>&1 || true
echo "Josiah Saves was removed. Your save data remains in ~/.local/share/JosiahSaves."

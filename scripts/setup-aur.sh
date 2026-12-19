#!/bin/sh
set -eu

command -v pacman >/dev/null 2>&1 || exit 0
if command -v yay >/dev/null 2>&1 || command -v paru >/dev/null 2>&1; then
    exit 0
fi

# A minimal Arch install may not have any sync databases yet.
if [ -s /var/lib/pacman/sync/core.db ] && [ -s /var/lib/pacman/sync/extra.db ]; then
    sudo pacman -S --needed --noconfirm base-devel git
else
    sudo pacman -Syu --needed --noconfirm base-devel git
fi
build_dir=$(mktemp -d)
trap 'rm -rf "$build_dir"' EXIT HUP INT TERM
git clone https://aur.archlinux.org/yay-bin.git "$build_dir/yay-bin"
(cd "$build_dir/yay-bin" && makepkg -si --noconfirm)

#!/bin/sh
set -eu

config="$HOME/.config"
if [ -e "$config/nvim" ] || [ -L "$config/nvim" ]; then
    exit 0
fi

# Publish only a complete checkout, so an interrupted clone can be retried.
stage=$(mktemp -d "$config/.lazyvim.XXXXXXXX")
trap 'rm -rf "$stage"' EXIT
git clone --depth 1 https://github.com/LazyVim/starter.git "$stage/nvim"
rm -rf "$stage/nvim/.git"
mv -n "$stage/nvim" "$config/"

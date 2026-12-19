#!/usr/bin/env bash
# One-time migration of copied skills. Never follow a link into another checkout.
set -eu
case "${1:-}" in
    ""|--backup) ;;
    *) echo "Usage: bash scripts/migrate-skills.sh [--backup]" >&2; exit 2 ;;
esac

external="$HOME/.local/share/mise-externals"
skills="$HOME/.agents/skills"
backup=
if [[ -L $skills || -L $HOME/.agents ]]; then
    echo "Review the symlink to $skills before migrating." >&2
    exit 1
fi

for source in "$HOME/.config/mise/vendor/pstack-skills"/* \
              "$external/mattpocock-skills/skills/"{productivity,engineering}/* \
              "$external/andrej-karpathy-skills/skills/karpathy-guidelines" \
              "$external/cursor-plugins/cursor-team-kit/skills/"{fix-merge-conflicts,thermo-nuclear-code-quality-review}; do
    target="$skills/${source##*/}"
    [[ -f $source/SKILL.md && -e $target && ! -L $target ]] || continue
    # symlink-each creates a real directory with linked files.
    [[ ! -L $target/SKILL.md ]] || continue
    printf 'Existing copy: %s\n' "$target"
    if [[ ${1:-} == --backup ]]; then
        if [[ -z $backup ]]; then
            mkdir -p "$HOME/.local/share"
            backup=$(mktemp -d "$HOME/.local/share/skills-backup.XXXXXXXX")
            printf 'Backing up to %s\n' "$backup"
        fi
        mv "$target" "$backup/"
    fi
done

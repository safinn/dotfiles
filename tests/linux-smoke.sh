#!/usr/bin/env bash
# Test a real install without mounting the host home or passing credentials.
set -euo pipefail
cd "$(dirname "$0")/.."
export COPYFILE_DISABLE=1
tar -cf - .gitignore bootstrap.sh config.toml config.{linux,personal,work}.toml \
    miserc.toml conf.d scripts files vendor |
    docker run --rm -i debian:stable-slim bash -ec '
        export DEBIAN_FRONTEND=noninteractive
        apt-get update -qq
        apt-get install -qq -y --no-install-recommends ca-certificates curl git
        mkdir /source
        cd /source
        tar -xf -
        git init -q
        git add .
        git -c user.name=Test -c user.email=test@example.invalid commit -qm fixture
        cd "$HOME"
        DOTFILES_REPO=/source bash /source/bootstrap.sh work --only packages,tools --yes
        export PATH="$HOME/.local/bin:$PATH"
        mise bootstrap --only packages,tools --yes
        test ! -e "$HOME/.config/fnox/config.toml"
        eval "$(mise env --shell bash)"
        zsh --version
        node --version
        go version
        aws --version
        sentry --version
        op --version
        fnox --version
    '

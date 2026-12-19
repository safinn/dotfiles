#!/usr/bin/env bash
set +x

ensure_mise() {
    local minimum=2026.12.7 version year month patch installer attempt
    local minimum_year minimum_month minimum_patch
    IFS=. read -r minimum_year minimum_month minimum_patch <<< "$minimum"
    mise=$(command -v mise || true)
    if [ -z "$mise" ] && [ -x "$HOME/.local/bin/mise" ]; then
        mise="$HOME/.local/bin/mise"
    fi
    if [ -z "$mise" ]; then
        if [ "$preview" = 1 ]; then
            printf 'Preview requires mise %s or newer. Run setup without --dry-run first.\n' "$minimum" >&2
            return 1
        fi
        command -v curl >/dev/null || { printf '%s\n' 'Install curl before running setup.' >&2; return 1; }
        (
            installer=$(mktemp) || exit
            trap 'rm -f "$installer"' EXIT
            curl -fsSL https://mise.run -o "$installer" || exit
            MISE_VERSION="v$minimum" MISE_INSTALL_PATH="$HOME/.local/bin/mise" sh "$installer"
        ) || return $?
        mise="$HOME/.local/bin/mise"
    fi
    for attempt in 1 2; do
        version=$(MISE_NO_CONFIG=1 "$mise" --version) || return $?
        if [[ "$version" =~ ^([0-9]+)\.([0-9]+)\.([0-9]+) ]]; then
            year=${BASH_REMATCH[1]} month=${BASH_REMATCH[2]} patch=${BASH_REMATCH[3]}
            if (( 10#$year > minimum_year || (10#$year == minimum_year && (10#$month > minimum_month || (10#$month == minimum_month && 10#$patch >= minimum_patch))) )); then
                break
            fi
        else
            printf 'Cannot read mise version: %s\n' "$version" >&2
            return 1
        fi
        if [ "$preview" = 1 ] || [ "$attempt" = 2 ]; then
            printf 'Setup requires mise %s or newer. Upgrade mise with its package manager or mise self-update.\n' "$minimum" >&2
            return 1
        fi
        MISE_NO_CONFIG=1 "$mise" self-update "$minimum" --no-plugins --yes || {
            printf '%s\n' 'Could not update mise. If package-managed, upgrade it with its package manager, then rerun setup.' >&2
            return 1
        }
    done

    export PATH="$(dirname "$mise"):$PATH"
    unset MISE_NO_CONFIG
}

authenticate() {
    local environment accounts token
    environment=$(MISE_NO_CONFIG=1 "$mise" env --shell bash 1password@latest fnox@1.48.0) || return $?
    eval "$environment" || return $?
    if ! op whoami >/dev/null 2>&1; then
        accounts=$(op account list --format=json) || return $?
        [ -n "$accounts" ] || { printf '%s\n' '1Password returned no account list.' >&2; return 1; }
        if ! { exec 3</dev/tty; } 2>/dev/null; then
            printf '%s\n' '1Password authentication needs a terminal. Rerun setup from an interactive terminal or provide a valid CLI session.' >&2
            return 1
        fi
        if [ "$(printf '%s' "$accounts" | tr -d '[:space:]')" = '[]' ]; then
            token=$(op account add --signin --raw <&3) || return $?
        else
            token=$(op signin --raw <&3) || return $?
        fi
        exec 3>&-
        if [ -n "$token" ]; then export OP_SESSION="$token"; fi
        op whoami >/dev/null 2>&1 || { printf '%s\n' '1Password authentication failed.' >&2; return 1; }
    fi
}

main() {
    local profile=${1:-} preview=0 mise argument pending= only= skip=
    case "$profile" in
        -h|--help)
            cat <<'HELP'
Usage: bash bootstrap.sh personal|work [mise bootstrap options]

  personal                        Set up this machine and remember the profile
  work --only packages,tools      Install apps and tools without signing in
  personal --update               Pull the latest config and reapply
  personal --dry-run              Preview using an existing mise installation
HELP
            return ;;
        personal|work) shift ;;
        *) echo 'Choose a profile: personal or work. Use --help for usage.' >&2; return 2 ;;
    esac

    # Inspect only the options that determine whether dotfiles need a session.
    for argument in "$@"; do
        case "$argument" in
            -n|--dry-run|-h|--help) preview=1 ;;
            --only|--skip) pending=$argument; continue ;;
            --only=*) only="$only,${argument#*=}" ;;
            --skip=*) skip="$skip,${argument#*=}" ;;
            *)
                case "$pending" in
                    --only) only="$only,$argument" ;;
                    --skip) skip="$skip,$argument" ;;
                esac ;;
        esac
        pending=
    done

    # A local run from the active checkout needs no clone, even with an SSH remote.
    if [[ -z ${DOTFILES_REPO:-} && -n ${BASH_SOURCE[0]:-} && ${BASH_SOURCE[0]} -ef "$HOME/.config/mise/bootstrap.sh" ]]; then
        set -- --save-env "$@"
    else
        set -- --adopt "${DOTFILES_REPO:-safinn/dotfiles}" --save-env "$@"
    fi
    cd "$HOME" || return 1
    ensure_mise || return $?
    if [[ $preview == 0 && ( -z $only || "$only," == *,dotfiles,* ) && "$skip," != *,dotfiles,* ]]; then
        authenticate || return $?
    fi
    # A piped launcher reads the script from stdin. Give mise the terminal back.
    if { exec 3</dev/tty; } 2>/dev/null; then
        exec 0<&3
        exec 3>&-
    fi
    exec "$mise" -E "$profile" bootstrap "$@"
}

main "$@"

# Dotfiles

One [mise bootstrap](https://mise.jdx.dev/bootstrap.html) configuration for personal and work machines. Choose the profile once. Mise detects the operating system.

## New machine

Run in an interactive terminal with Bash and curl. Use `work` in place of `personal` for a work machine.

```sh
curl -fsSL https://raw.githubusercontent.com/safinn/dotfiles/main/bootstrap.sh | bash -s -- personal
```

To install **only apps and tools**, without signing in to 1Password, deploying dotfiles or changing the login shell, use this instead.

```sh
curl -fsSL https://raw.githubusercontent.com/safinn/dotfiles/main/bootstrap.sh | bash -s -- work --only packages,tools
```

These URLs use the published `main` branch. For a local test of a **committed** checkout on a fresh machine, run `DOTFILES_REPO="$PWD" bash bootstrap.sh personal`. Mise clones that Git repository, so uncommitted edits are excluded. An existing active checkout can run its own `bash bootstrap.sh personal` directly.

The launcher installs mise 2026.12.7 if needed, keeps newer versions, and tries to upgrade older standalone copies. If a package manager owns an older mise, upgrade it there. Git is needed for cloning. Mise can offer to install prerequisites. Package installation may require administrator approval.

Mise [adopts the repository](https://mise.jdx.dev/cli/bootstrap.html) at `~/.config/mise`. The selected profile is saved in the ignored `miserc.local.toml`. Full setup selects Zsh. Open a new login session when it finishes. After a packages-only setup, use `~/.local/bin/mise` if the newly installed binary isn't on PATH yet.

### 1Password

Full setup prepares the CLI and fnox before deploying files. It reuses a valid session or prompts for sign-in. For multiple accounts, select one with `OP_ACCOUNT`. The launcher keeps the session in the setup process. A later apply needs an authenticated CLI. To finish setup after installing only packages, run `bash ~/.config/mise/bootstrap.sh work` with the same profile.

Sign in to the desktop app and enable its [SSH agent](https://developer.1password.com/docs/ssh/get-started/) for SSH and Git signing. Enable CLI integration to use desktop authentication. CLI sign-in alone does not start the agent.

## Everyday commands

Run from your home directory to avoid picking up a project's mise configuration.

| Goal | Command |
| --- | --- |
| Apply the current checkout | `mise bootstrap` |
| Pull configuration and external repos, then apply | `mise bootstrap --update` |
| Install missing apps and tools | `mise bootstrap --only packages,tools` |
| Install and upgrade apps and tools | `mise bootstrap --only packages,tools --upgrade` |
| Preview changes | `mise bootstrap --dry-run` |
| Apply dotfiles using existing checkouts | `mise dot apply` |
| Install CLI tools only | `mise install` |
| Refresh external repos and deploy their files | `mise bootstrap repos update && mise dot apply` |
| Regenerate Zsh completions | `mise run completions` |

Use `--only packages` for applications alone. It runs the Arch prerequisite hook. The lower-level `mise bootstrap packages apply` skips that hook. Previewing third-party taps such as Aerospace can require Ruby 3. A preview of secret-backed files may require an existing session.

## What gets installed

| Platform | Both profiles | Personal additions | Work additions |
| --- | --- | --- | --- |
| macOS | Git, Zsh, btop, 1Password, Nerd Font, VS Code, WezTerm, LazyVim starter | Firefox, Itsycal, Aerospace | Chrome, Docker Desktop, Bruno, DBeaver |
| Arch | Git, Zsh, btop, 1Password, Nerd Font, VS Code, WezTerm nightly | Firefox | Docker, Bruno, DBeaver |
| apt or dnf Linux | Git and Zsh | Shared CLI tools and personal files | Shared CLI tools and work files |

All platforms get the shared mise tools. Work adds AWS CLI and Sentry CLI. Personal adds private SSH hosts. The Git signing public key comes from the selected 1Password vault. Private keys stay in 1Password. Linux keeps its existing Neovim configuration and installs the libatomic runtime needed by Node. On apt and dnf systems, install the desktop app separately if using the agent.

Mise manages macOS formulae and casks directly. Review an existing Homebrew installation before adopting it. Arch uses pacman and yay or paru. If neither helper is present, the hook builds yay-bin as the current user. Use a regular user with sudo access. Initialising missing pacman databases also performs a system upgrade.

## Where to make changes

| Change | File |
| --- | --- |
| Shared CLI tool or version | [config.toml](config.toml) |
| Profile-specific tools and files | [config.personal.toml](config.personal.toml), [config.work.toml](config.work.toml) |
| Operating system settings | [config.macos.toml](config.macos.toml), [config.linux.toml](config.linux.toml) |
| Application | [conf.d/packages.toml](conf.d/packages.toml) |
| Common file or shell setup | [conf.d/dotfiles.toml](conf.d/dotfiles.toml) and [files/](files/) |
| Git signing and 1Password references | [conf.d/secrets.toml](conf.d/secrets.toml) and [files/fnox/](files/fnox/) |
| Skills, completions and external checkouts | [conf.d/externals.toml](conf.d/externals.toml) |

Add a shared tool with `mise use --path ~/.config/mise/config.toml TOOL`. Keep machine-specific requests in the ignored `config.local.toml`. New `mise use --global` requests default there. Updating an existing tool can edit its original declaration.

On macOS, `mise bootstrap` fetches the [LazyVim starter](https://github.com/LazyVim/starter) into `~/.local/share/mise-externals/lazyvim-starter`. Before applying dotfiles, mise copies the starter's tracked files into `~/.config/nvim` only if that directory is absent. Git metadata stays in the external checkout. Mise manages only [theme.lua](files/neovim/theme.lua) inside Neovim, so updates preserve your other edits and deletions. For first-time setup with just these phases, run `mise bootstrap --only repos,dotfiles`.

External repositories live under `~/.local/share/mise-externals` and refresh explicitly with `--update`. Save changes in those checkouts before updating. The customised pstack snapshot stays pinned in [vendor/](vendor/) with its licences. It does not follow upstream automatically. Native Codex agent setup is separate.

## Migrating an existing machine

1. Back up any existing `~/.config/mise` before first adoption. A populated, unrelated directory blocks adoption. Keep your old chezmoi checkout until verification is complete. Review existing `~/.config/fnox/config.toml`, Git and SSH files before replacing them.
2. For existing skills, run the launcher with `--only repos` first. Compare any conflicting copies in `~/.agents/skills` with the sources in [conf.d/externals.toml](conf.d/externals.toml). Move those copies to a private backup outside the skills directory. Leave unrelated skills and working links in place.
3. Run the launcher with the same profile for full setup. Review any conflicts instead of forcing replacements. To recover an old skill, remove or exclude its managed declaration, remove only the managed links for that name, and restore the backed-up directory into an empty destination.

A profile determines what gets applied. Switching profiles does not uninstall previous apps or delete previously written private files. Review those explicitly when repurposing a machine.

## Checks

Run the local checks with Python 3, Git, Zsh and mise installed.

```sh
python3 -m unittest discover -s tests -v
python3 tests/check_migration.py
```

These checks use disposable homes, local Git repositories and placeholder secrets. They cover adoption, updates, saved profiles, the four OS/profile combinations, permissions, shell startup, migration conflicts and repeated application. They do not install system packages or access a real vault.

For an optional networked test, run `bash tests/linux-smoke.sh` with Docker. It installs the complete work toolset in a disposable Debian container and repeats the install using the saved profile. It needs no host home mount or 1Password credentials.

# Migration from chezmoi to mise

Historical inventory: the repository has since been converted to mise. See
the [README](../README.md) for the current setup. The inventory and checklist below describe the November migration.

Baseline: `main` at `96ea74c`; inventory date: 2026-11-12. This is a description of the current repository and a checklist for migration, not a claim that the replacements have been tested. The hidden `.research` directory is ignored by chezmoi and is not deployed.

## Version baseline

- Use mise **2026.11.6** as the initial migration baseline: this is the version installed locally and its CLI exposes `bootstrap`. This is a conservative starting version, not a verified minimum for every feature we may choose.
- Once the configuration is implemented, set `min_version` to the oldest version actually tested with all of its features, at least the baseline unless compatibility testing justifies lowering it. Ensure the fresh-machine installer checks it before running bootstrap. [mise version requirements](https://mise.jdx.dev/releases.html)
- Baseline chezmoi is 2.70.5. Keep it available until cutover is verified.

## Current first run and environments

- `bootstrap.sh` installs mise if missing, uses it to install the 1Password CLI and chezmoi, and runs `chezmoi init safinn/dotfiles`.
- `chezmoi init` asks once whether the machine is personal and persists that choice in chezmoi data. After the user signs in to 1Password, `chezmoi apply && mise install` deploys files and installs tools.
- Personal and work both use the same Git name and email, but different 1Password signing-key references. Personal gets private SSH hosts, Firefox and Itsycal; Aerospace is personal macOS only. Work gets Chrome, Docker, Bruno and DBeaver, plus AWS CLI and Sentry CLI as mise tools.
- macOS gets the repository's Neovim customization and LazyVim starter; Linux leaves the existing Neovim setup alone. Linux package behavior distinguishes Arch from apt/dnf.
- Preserve a single persistent personal/work selection. Establish the selection before the relevant mise configuration and templates are evaluated.

## Managed files and secrets

| Target | Current source and behavior |
| --- | --- |
| `~/.zshrc` | `dot_zshrc.tmpl`: macOS Homebrew initialization, mise and Starship activation, completions, aliases and functions. |
| `~/completions.zsh` | `completions.zsh`: completion paths and setup. |
| `~/.gitconfig` | `dot_gitconfig.tmpl`: personal/work public signing key from the appropriate 1Password vault; 1Password SSH signing program varies by OS. |
| `~/.ssh/config` | `private_dot_ssh/private_config.tmpl`: 1Password SSH agent path varies by OS; personal hosts are read from 1Password. Preserve chezmoi's private permissions and parent directory protection. |
| `~/.config/mise/config.toml` | `dot_config/mise/config.toml.tmpl`: global tool requests and work-only tools. Preserve the complete list and pinned versions. |
| `~/.config/starship.toml`, `~/.wezterm.lua`, `~/.docker/daemon.json` | Ordinary files from corresponding source paths. |
| `~/.aerospace.toml` | Personal macOS only. |
| `~/.config/nvim/lua/plugins/theme.lua` | macOS only; layered over the LazyVim starter external. |
| `~/.claude/skills` | Symlink to `../.agents/skills`. |

1Password references are in the Git and SSH templates; the key used for Git signing is a public key, while the personal SSH hosts are private configuration. SSH authentication and signing use the 1Password app and agent, not exported private keys. The replacement can call `op` without fnox. Bootstrap must install the CLI and obtain authentication before mise evaluates templates requiring those values. Avoid logging secret values; verify target permissions and collision behavior.

## Packages and tools

- `.chezmoidata/packages.toml` is the authoritative package inventory, including platform names and personal/work scopes. The macOS script trusts third-party taps then uses `brew bundle`; the before script installs Homebrew if absent.
- The existing Arch script installs `yay-bin` if necessary and uses yay for repository and AUR packages. On apt/dnf, it installs only `zsh` and `git`; an unknown manager prints a warning. The mise migration intentionally assumes Arch for Linux and drops the apt/dnf fallback.
- Mise bootstrap supports package declarations and environment filters, but AUR needs an existing helper. Validate the Aerospace tap/cask, first-run bootstrap and existing installs. In particular, mise's own Homebrew implementation has different platform and cask behavior from `brew bundle`; do not assume identical ownership or upgrade behavior. [Packages](https://mise.jdx.dev/bootstrap/packages/) · [casks](https://mise.jdx.dev/bootstrap/packages/brew-cask.html)
- `dot_config/mise/config.toml.tmpl` is authoritative for tools: preserve all entries, pins (`go`, `fzf`, `neovim`) and personal/work conditions. `latest` requests are not fixed versions.
- The mise completion script regenerates `~/.zsh/completions/_mise` when the rendered mise version changes. Preserve its trigger and ensure it runs after required tools are available.

## External content

`.chezmoiexternal.toml` fetches archives with a 168-hour refresh period; apply can force refresh with `--refresh-externals`.

- zsh-users/zsh-completions: full archive into `~/.zsh/zsh-completions`, exact replacement.
- mattpocock/skills: selected productivity and engineering skills flattened into `~/.agents/skills`; other entries are retained.
- multica-ai/andrej-karpathy-skills: selected `karpathy-guidelines` into its individual directory, exact replacement.
- cursor/plugins: selected `thermo-nuclear-code-quality-review` and `fix-merge-conflicts` into individual skill directories, exact replacement.
- LazyVim/starter: macOS only, into `~/.config/nvim`; non-exact so generated files such as `lazy-lock.json` survive, with the local theme layered on top.

Mise repository declarations can clone and update individual checkouts, but combining selected subdirectories, collision handling, preserving hand-installed skills and the weekly refresh require an explicit design and tests. Existing target directories may not be Git checkouts; migration must not overwrite them blindly. [Repository behavior](https://mise.jdx.dev/bootstrap/repos.html)

## Acceptance checklist

Validation on 2026-11-12: isolated fresh-home checks exercised personal/work
and selected macOS/Linux configuration files with mocked fnox and fixture
checkouts. These are configuration-selection tests on macOS, not Arch tests.
They exclude chezmoi's package scripts and do not install host packages. On the
current Mac, personal and work package previews pass when Ruby 3.4 is supplied
explicitly; the normal fresh bootstrap does not yet supply Ruby before the
package phase. Docker Desktop and other Linux VM tools were unavailable. The
real personal 1Password references, SSH settings and Git signing were verified
earlier; the work vault has not been tested here.

- [ ] Exercise personal and work on macOS and Arch Linux.
- [ ] Confirm persistent environment selection, OS conditions and work-only tools.
- [ ] Compare intended target contents, symlinks and permissions against chezmoi; protect existing user files.
- [ ] Verify fresh install with 1Password sign-in, Git signing and SSH agent; do not expose private data.
- [ ] Check all package names, casks, tap and AUR helper behavior, including repeat runs and upgrade semantics.
- [ ] Verify external update, selection, overlap and preservation of unmanaged skills and Neovim-generated files.
- [ ] Verify mise completions regenerate at the right time.
- [ ] Test initial bootstrap, dry run, repeated application, updates and recovery on isolated homes or disposable machines.
- [ ] Update README and bootstrap entry point, then remove chezmoi only after parity is demonstrated.

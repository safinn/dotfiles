# mise bootstrap and fnox assessment

Historical assessment: the later migration replaced chezmoi with mise and fnox.
See the repository README for the current setup.

Research date: 2026-11-12. The sources below describe current upstream behavior; check version compatibility before adopting it.

## Current setup

`bootstrap.sh` installs mise, the 1Password CLI and chezmoi, then initializes the repository. After 1Password sign-in, `chezmoi apply` deploys templates and runs installation scripts, and `mise install` installs development tools. Machine scope is selected through chezmoi's `promptBoolOnce`. `dot_gitconfig.tmpl` and `private_dot_ssh/private_config.tmpl` read from 1Password. `.chezmoiexternal.toml` downloads selected archives on a weekly refresh schedule, combining multiple sources in shared directories.

## Alternatives

- [mise bootstrap](https://mise.jdx.dev/bootstrap.html) declares packages, files, repositories, dotfiles, platform settings, services, tools and tasks, and supports planning and dry runs. The local installed mise 2026.11.6 exposes `mise bootstrap` and these preview commands. A package-only migration could replace the rendered Homebrew and Arch package scripts while preserving chezmoi's files and externals.
- [mise packages](https://mise.jdx.dev/bootstrap/packages/) supports brew, brew-cask, pacman, AUR, apt and dnf, with OS and environment filters and manager-specific names. `latest` means install if missing; use upgrade for existing packages. [AUR](https://mise.jdx.dev/bootstrap/packages/) requires an existing yay or paru helper; verify first-run setup and custom tap behavior before deleting current scripts. [Homebrew formulae](https://mise.jdx.dev/bootstrap/packages/brew.html) have platform-specific limitations; [cask support](https://mise.jdx.dev/bootstrap/packages/brew-cask.html) has limitations and may replace an existing app unless adopted. Validate the exact packages in a disposable machine.
- [mise dotfiles](https://mise.jdx.dev/dotfiles.html) supports symlinks, copies, templates, groups, history and fnox-backed files. Full migration still entails rewriting chezmoi templates, per-machine choices, deployment semantics and external archive management; parity with selective nested archive extraction and scheduled refresh is not established. It could remove chezmoi once those details have equivalents, but fewer tools need not mean less configuration.
- [fnox](https://fnox.jdx.dev/guide/mise-integration.html) adds provider-independent secret references, profiles, command-scoped injection and optional caches. Its [1Password integration](https://fnox.jdx.dev/providers/1password.html) still needs provider authentication; current chezmoi templates already read 1Password directly. For separate projects or CI, [fnox exec](https://fnox.jdx.dev/guide/running-commands.html) injects secrets into a child process; [mise's optional task grants](https://mise.jdx.dev/environments/secrets/fnox.html) restrict secrets to named tasks but are experimental. These capabilities do not themselves eliminate sign-in, or improve the existing signing-key/SSH templates without a new requirement.
- [Repository bootstrap](https://mise.jdx.dev/bootstrap/from-repository.html) supports a repository entry point, but the existing repository has chezmoi source naming and a templated global mise config, so it is not immediately usable as the documented mise project without restructuring. Authenticate to 1Password before templates that require secrets are rendered; bootstrap secret resolution and apply order must be checked for a fresh machine.

## Recommendation

Keep chezmoi as the file and external owner. Trial mise bootstrap solely for package declarations on one disposable machine and compare first-run, repeat-run, work/personal and macOS/Arch behavior before replacing scripts. Use fnox only when there is a concrete need for per-project or CI secrets, profiles, other providers, or caching. A full migration is feasible in principle but is not demonstrably simpler for this repository until external archives and first-run behavior have verified replacements.

This note lives in a hidden source directory, which [chezmoi ignores by default](https://www.chezmoi.io/reference/special-directories/), so it is not deployed into the home directory.

# Mise updates checked on 2026-11-21

The stable release checked through GitHub's release API was
[2026.11.12](https://github.com/jdx/mise/releases/tag/v2026.11.12).
That was the minimum for the November migration. The current setup is documented in the [README](../README.md). Checks used its downloaded binary and
tagged source, with temporary HOME and XDG directories.

## Changes used

- Bootstrap pulls the global config before loading it on `--update` in 2026.11.9,
  and the source config on `--from --update` in 2026.11.10.
  The isolated Git fixture asserts that a newly pulled dotfile declaration applies
  in the same invocation. This is a regression check of the current behavior;
  it does not establish a reproduced failure on the old version.
  See [the global-config fix](https://github.com/jdx/mise/pull/15731) and
  [the source-config fix](https://github.com/jdx/mise/pull/15841).
- Explicit tool execution keeps tool directories ahead of inherited PATH entries
  in 2026.11.10. The launcher prepares `1password@latest` and `fnox@1.48.0` through
  checked, configuration-free `mise env --shell bash` output before authentication.
  See [the PATH fix](https://github.com/jdx/mise/pull/15838) and
  [the tagged env implementation](https://github.com/jdx/mise/blob/v2026.11.12/src/cli/env.rs).
- Third-party Homebrew tap support improves in 2026.11.11, including bottle
  installation and private release assets. Existing package declarations benefit
  without a new package abstraction. See [the bottle fix](https://github.com/jdx/mise/pull/15893)
  and [the private-asset fix](https://github.com/jdx/mise/pull/15898).
- Copied-dotfile protection improves in 2026.11.7 and 2026.11.8. Mise refuses to
  overwrite edited copies without a terminal and warns about changed copy targets.
  The launcher reconnects native bootstrap input to the terminal for confirmation
  prompts. It does not force replacements. See [the refusal fix](https://github.com/jdx/mise/pull/15565)
  and [the drift warning](https://github.com/jdx/mise/pull/15600).
- `mise completion zsh --install` replaces the custom completion-writing shell.
  Its standard XDG directory now precedes the legacy directory in `fpath`.
  Tests invoke the real installer, validate generated Zsh, repeat installation,
  and verify that a foreign file survives a failed install. Shell smoke checks
  assert that `compinit` registers `_mise`. See [the tagged completion docs](https://github.com/jdx/mise/blob/v2026.11.12/docs/cli/completion.md).

The default `1password` backend uses a vfox plugin embedded in the released
binary. Its installation hook downloads the CLI archive without Git, so tool
preparation can precede native bootstrap's Git prerequisite setup. See [the
embedded plugin](https://github.com/jdx/mise/tree/v2026.11.12/crates/vfox/embedded-plugins/vfox-1password)
and [the embedded-plugin installation check](https://github.com/jdx/mise/blob/v2026.11.12/src/plugins/vfox_plugin.rs).

The official installer normally delays releases for 24 hours. Fresh installation
sets `MISE_VERSION=v2026.11.12` and `MISE_INSTALL_PATH` explicitly. Older engines
use native `self-update 2026.11.12 --no-plugins --yes`; package-manager refusals
remain errors with an upgrade instruction. Native bootstrap `--self-update` is
an explicit user option. See [the tagged installation docs](https://github.com/jdx/mise/blob/v2026.11.12/docs/installing-mise.md)
and [the bootstrap self-update change](https://github.com/jdx/mise/pull/15897).

## Deliberately retained

Existing native groups, the writable LazyVim seed behavior, and the Arch AUR
helper remain. New MacPorts, services, and permission aliases do not improve this
configuration. Zsh still needs an installed completion file; the activation-only
completion note applies to Nushell. Tool versions and settings stay unchanged
apart from the minimum engine version. Authentication stays outside config hooks
because hooks cannot export a session back into the parent that loads config.
The pstack snapshot is unchanged.

The launcher tests mock mise, curl, and 1Password. PTY tests pipe the entire
launcher through stdin while supplying authentication input through the terminal.
They also check raw-token secrecy, native confirmation input, failures, argument
boundaries, version handling, and previews. No test accesses a real account or
installs host packages. An actual Arch first-run deployment remains untested.

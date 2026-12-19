"""Exercise a fresh mise setup without installing packages or accessing 1Password."""

import json
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile

from mise_fixture import MISE, copy_config, external_fixtures, isolated_env, put

if not all((MISE, shutil.which("zsh"))):
    raise SystemExit("mise and zsh are required")


def check_shell(home, platform, env, mise_path):
    for path in (home / mise_path, home / ".local/share/mise/shims/starship"):
        put(path, '#!/bin/sh\nprintf "%s %s\\n" "$0" "$*" >> "$HOME/startup.log"\n')
        path.chmod(0o755)
    script = '''
function /opt/homebrew/bin/brew() { print -u2 brew-unavailable; return 127; }
OSTYPE="$1"
function go() { print -r -- "$HOME/go"; }
source "$HOME/.zshrc"
print -r -- "$PATH"
alias v
[[ ${_comps[mise]} == _mise ]] || exit 3
functions git_current_branch >/dev/null
'''
    result = subprocess.run(["zsh", "-f", "-c", script, "smoke",
                             "darwin" if platform == "macos" else "linux-gnu"],
                            env={**env, "PATH": str(home / "test-bin") + ":/usr/bin:/bin"},
                            cwd=home, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr
    assert not result.stderr, result.stderr
    paths = result.stdout.splitlines()[0].split(":")
    assert str(home / ".local/bin") in paths
    assert ("/opt/homebrew/bin" in paths) == (platform == "macos")
    assert ("/opt/homebrew/sbin" in paths) == (platform == "macos")
    assert "v=nvim" in result.stdout
    assert (home / "startup.log").read_text().splitlines() == [
        f"{home}/{mise_path} activate zsh",
        f"{home}/.local/share/mise/shims/starship init zsh",
    ]


def check_machine(scope, platform):
    with tempfile.TemporaryDirectory(prefix="fresh-migration-") as tmp:
        home = Path(tmp)
        env = isolated_env(home)

        def run(args):
            result = subprocess.run(args, env=env, cwd=tmp, text=True,
                                    capture_output=True, timeout=90)
            if result.returncode:
                raise RuntimeError(f"{scope}/{platform}: {args[0]}: {result.stderr}")
            return result

        config = home / ".config/mise"
        copy_config(config)
        (config / "miserc.local.toml").write_text(f'env = ["{scope}"]\n')
        bindir = home / "test-bin"
        bindir.mkdir()
        fnox = bindir / "fnox"
        fnox.write_text('''#!/bin/sh
[ -f "$HOME/.config/fnox/config.toml" ] || exit 2
case "$*" in
 *private-hosts*) printf "Host example\\n  HostName example.invalid\\n";;
 *git-signing.pub*)
    if grep -q 'op://Employee/' "$HOME/.config/fnox/config.toml"; then
        printf "ssh-ed25519 WORK\\n"
    else
        printf "ssh-ed25519 PERSONAL\\n"
    fi;;
 *) exit 1;;
esac
''')
        fnox.chmod(0o755)
        env["PATH"] = str(bindir) + ":" + str(Path(MISE).parent) + ":" + env["PATH"]

        external_fixtures(home, env)

        mise = [MISE, "-E", f"{scope},{platform}"]
        configs = json.loads(run(mise + ["config", "ls", "--json"]).stdout)
        work_loaded = any(item["path"].endswith("/config.work.toml") for item in configs)
        assert work_loaded == (scope == "work")
        run(mise + ["dot", "apply"])
        run(mise + ["run", "--skip-tools", "completions"])
        assert (home / ".ssh/config").exists()
        assert (home / ".ssh/git-signing.pub").exists()
        assert (home / ".ssh/private-hosts").exists() == (scope == "personal")
        assert stat.S_IMODE((home / ".ssh").stat().st_mode) == 0o700
        assert stat.S_IMODE((home / ".ssh/config").stat().st_mode) == 0o600
        assert stat.S_IMODE((home / ".ssh/git-signing.pub").stat().st_mode) == 0o600
        assert (home / ".agents/skills/pstack-poteto-mode/SKILL.md").exists()
        assert (home / ".claude/skills").is_symlink()
        assert (home / ".aerospace.toml").exists() == (scope == "personal" and platform == "macos")
        assert (home / ".config/nvim/lua/plugins/theme.lua").exists() == (platform == "macos")
        assert ("/Applications/" in (home / ".config/git/signing-os").read_text()) == (platform == "macos")
        assert (home / ".config/nvim/init.lua").is_file() == (platform == "macos")
        assert not (home / ".config/nvim/.git").exists()
        assert (home / ".local/share/zsh/site-functions/_mise").read_text().startswith("#compdef mise")
        for name in ("alpha", "beta", "pstack-poteto-mode"):
            assert (home / ".agents/skills" / name / "SKILL.md").is_symlink()
        assert (home / ".ssh/git-signing.pub").read_text().strip() == f"ssh-ed25519 {scope.upper()}"
        assert "signingkey = ~/.ssh/git-signing.pub" in (home / ".gitconfig").read_text()
        assert ("Include ~/.ssh/private-hosts" in (home / ".ssh/config").read_text()) == (scope == "personal")
        if scope == "personal":
            assert stat.S_IMODE((home / ".ssh/private-hosts").stat().st_mode) == 0o600
        check_shell(home, platform, env, "test-bin/mise" if scope == "work" else ".local/bin/mise")
        subprocess.run(["zsh", "-n", str(home / ".zshrc")], check=True)
        assert "all files are applied" in run(mise + ["dot", "apply"]).stderr
        git_before = (home / ".gitconfig").read_bytes()
        ssh_before = (home / ".ssh/config").read_bytes()
        fnox.write_text("#!/bin/sh\nexit 1\n")
        failed = subprocess.run(mise + ["dot", "apply"], env=env, cwd=tmp,
                                text=True, capture_output=True, timeout=90)
        assert failed.returncode != 0
        assert (home / ".gitconfig").read_bytes() == git_before
        assert (home / ".ssh/config").read_bytes() == ssh_before
        print(f"{scope} {platform}: fresh isolated deployment and repeat passed", flush=True)


if __name__ == "__main__":
    for platform in ("macos", "linux"):
        for scope in ("personal", "work"):
            check_machine(scope, platform)

import os
from pathlib import Path
import shutil
import subprocess

REPO = Path(__file__).resolve().parents[1]
MISE = shutil.which("mise")


def put(path, contents):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(contents)


def isolated_env(home):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("MISE_", "XDG_", "FNOX_", "OP_", "GIT_"))}
    env.update({"HOME": str(home), "XDG_CONFIG_HOME": str(home / ".config"),
                "XDG_DATA_HOME": str(home / ".local/share"),
                "XDG_CACHE_HOME": str(home / ".cache"),
                "XDG_STATE_HOME": str(home / ".local/state"),
                "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
                "MISE_AUTO_INSTALL": "false", "MISE_NO_HOOKS": "1",
                "MISE_AUTO_ENV": "false"})
    return env


def external_fixtures(home, env):
    # Let the real macOS hook clone a local starter. Never contact GitHub in tests.
    env.pop("MISE_NO_HOOKS", None)
    env["GIT_ALLOW_PROTOCOL"] = "file"
    starter = home / "starter"
    put(starter / "init.lua", "starter init")
    put(starter / "lua/config/options.lua", "starter options")
    put(starter / ".hidden", "starter dotfile")
    for args in (["init", "--quiet"], ["add", "."],
                 ["-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                  "commit", "--quiet", "-m", "starter"]):
        subprocess.run(["git", "-C", str(starter), *args], env=env, check=True)
    env["GIT_CONFIG_GLOBAL"] = str(home / "fixture.gitconfig")
    put(home / "fixture.gitconfig", f'[url "{starter.as_uri()}"]\n    insteadOf = https://github.com/LazyVim/starter.git\n')

    external = home / ".local/share/mise-externals"
    for category, name in (("productivity", "alpha"), ("engineering", "beta")):
        put(external / f"mattpocock-skills/skills/{category}/{name}/SKILL.md", name)
        put(external / f"mattpocock-skills/skills/{category}/README.md", category)
    put(external / "zsh-completions/src/_fixture", "# fixture")
    put(external / "andrej-karpathy-skills/skills/karpathy-guidelines/SKILL.md", "karpathy")
    put(external / "diagram-design/skills/diagram-design/SKILL.md", "diagram")
    for name in ("deslop", "fix-merge-conflicts", "thermo-nuclear-code-quality-review"):
        put(external / "cursor-plugins/cursor-team-kit/skills" / name / "SKILL.md", name)
    return external


def copy_config(destination):
    """Copy shared declarations and sources only, never a developer's local files."""
    destination.mkdir(parents=True, exist_ok=True)
    for name in ("config.toml", "miserc.toml", ".gitignore", "config.personal.toml",
                 "config.work.toml", "config.linux.toml", "config.macos.toml"):
        shutil.copy2(REPO / name, destination / name)
    for name in ("conf.d", "scripts", "files", "vendor"):
        shutil.copytree(REPO / name, destination / name)

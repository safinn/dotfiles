import os
from pathlib import Path
import shutil

REPO = Path(__file__).resolve().parents[1]
MISE = shutil.which("mise")
STARTER_FILES = (
    ".gitignore", ".neoconf.json", "LICENSE", "README.md", "init.lua",
    "lua/config/autocmds.lua", "lua/config/keymaps.lua", "lua/config/lazy.lua",
    "lua/config/options.lua", "lua/plugins/example.lua", "stylua.toml",
)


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


def external_fixtures(home):
    external = home / ".local/share/mise-externals"
    for category, name in (("productivity", "alpha"), ("engineering", "beta")):
        put(external / f"mattpocock-skills/skills/{category}/{name}/SKILL.md", name)
        put(external / f"mattpocock-skills/skills/{category}/README.md", category)
    put(external / "zsh-completions/src/_fixture", "# fixture")
    put(external / "andrej-karpathy-skills/skills/karpathy-guidelines/SKILL.md", "karpathy")
    put(external / "diagram-design/skills/diagram-design/SKILL.md", "diagram")
    for name in ("deslop", "fix-merge-conflicts", "thermo-nuclear-code-quality-review"):
        put(external / "cursor-plugins/cursor-team-kit/skills" / name / "SKILL.md", name)
    for name in STARTER_FILES:
        put(external / "lazyvim-starter" / name, f"starter {name}\n")
    return external


def copy_config(destination):
    """Copy shared declarations and sources only, never a developer's local files."""
    destination.mkdir(parents=True, exist_ok=True)
    for name in ("config.toml", "miserc.toml", ".gitignore", "config.personal.toml",
                 "config.work.toml", "config.linux.toml", "config.macos.toml"):
        shutil.copy2(REPO / name, destination / name)
    for name in ("conf.d", "scripts", "files", "vendor"):
        shutil.copytree(REPO / name, destination / name)

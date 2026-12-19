import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from mise_fixture import MISE, REPO, external_fixtures, isolated_env, put


@unittest.skipUnless(MISE, "mise is required")
class NativeDeploymentTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="mise-native-test-")
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)
        self.env = isolated_env(self.home)
        config = self.home / ".config/mise"
        put(config / "config.toml", "[settings]\nexperimental = true\n")
        for folder in ("vendor", "files"):
            shutil.copytree(REPO / folder, config / folder)
        for fragment in ("externals", "dotfiles"):
            name = f"conf.d/{fragment}.toml"
            put(config / name, (REPO / name).read_text())
        shutil.copy2(REPO / "config.macos.toml", config)
        self.external = external_fixtures(self.home, self.env)

    def mise(self, *args, success=True):
        result = subprocess.run([MISE, "-E", "macos", *args], env=self.env,
                                cwd=self.home, capture_output=True, text=True, timeout=90)
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stderr)
        return result

    def test_native_skill_groups_combine_and_repeat_without_touching_unmanaged(self):
        skills = self.home / ".agents/skills"
        put(skills / "local/SKILL.md", "hand-installed")
        self.mise("dot", "apply")
        for name in ("alpha", "beta", "pstack-poteto-mode"):
            self.assertTrue((skills / name / "SKILL.md").is_symlink(), name)
        for name in ("karpathy-guidelines", "diagram-design", "deslop", "fix-merge-conflicts",
                     "thermo-nuclear-code-quality-review"):
            self.assertTrue((skills / name).is_symlink(), name)
            self.assertTrue((skills / name / "SKILL.md").is_file(), name)
        self.assertEqual((self.home / ".claude/skills").resolve(), skills.resolve())
        self.assertFalse((skills / "README.md").exists())
        self.assertFalse((skills / "LICENSE").exists())
        put(self.external / "mattpocock-skills/skills/productivity/alpha/SKILL.md", "changed")
        self.assertEqual((skills / "alpha/SKILL.md").read_text(), "changed")
        self.mise("dot", "apply")
        self.assertEqual((skills / "local/SKILL.md").read_text(), "hand-installed")

    def test_occupied_skill_destination_fails_and_preserves_real_file(self):
        target = self.home / ".agents/skills/alpha/SKILL.md"
        put(target, "local file")
        self.mise("dot", "apply", success=False)
        self.assertFalse(target.is_symlink())
        self.assertEqual(target.read_text(), "local file")

    def test_occupied_selected_skill_directory_fails_without_overwrite(self):
        target = self.home / ".agents/skills/karpathy-guidelines/SKILL.md"
        put(target, "local edits")
        self.mise("dot", "apply", success=False)
        self.assertEqual(target.read_text(), "local edits")
        self.assertFalse(target.parent.is_symlink())

    def test_edited_managed_copy_is_preserved_without_a_terminal(self):
        self.mise("dot", "apply")
        target = self.home / ".zshrc"
        target.write_text("local shell edit\n")
        self.mise("dot", "apply", success=False)
        self.assertEqual(target.read_text(), "local shell edit\n")

    def test_lazyvim_clones_external_and_installs_once_before_theme(self):
        # Keep the macOS repo declaration and redirect only its download to a local Git repo.
        (self.home / ".config/mise/conf.d/externals.toml").unlink()
        checkout = self.external / "lazyvim-starter"
        origin = checkout.rename(self.home / "starter")
        self.env["GIT_CONFIG_GLOBAL"] = str(self.home / "fixture.gitconfig")
        put(self.home / "fixture.gitconfig",
            f'[url "{origin.as_uri()}"]\n    insteadOf = https://github.com/LazyVim/starter.git\n')
        nvim = self.home / ".config/nvim"
        self.mise("bootstrap", "--only", "repos,dotfiles", "--dry-run")
        self.assertFalse(checkout.exists())
        self.assertFalse(nvim.exists())
        self.mise("bootstrap", "--only", "repos,dotfiles")
        self.assertTrue((checkout / ".git").is_dir())
        self.assertEqual((nvim / "init.lua").read_text(), "starter init")
        self.assertEqual((nvim / ".hidden").read_text(), "starter dotfile")
        self.assertFalse((nvim / ".git").exists())
        self.assertEqual((nvim / "lua/plugins/theme.lua").read_bytes(),
                         (REPO / "files/neovim/theme.lua").read_bytes())

        put(nvim / "init.lua", "local edit")
        put(nvim / "lazy-lock.json", "generated")
        (nvim / "lua/config/options.lua").unlink()
        origin.rename(self.home / "offline")
        self.mise("dot", "apply")
        self.assertEqual((nvim / "init.lua").read_text(), "local edit")
        self.assertEqual((nvim / "lazy-lock.json").read_text(), "generated")
        self.assertFalse((nvim / "lua/config/options.lua").exists())

    def test_lazyvim_skips_existing_config_without_init_lua(self):
        nvim = self.home / ".config/nvim"
        put(nvim / ".git/config", "existing repository")
        self.mise("dot", "apply")
        self.assertEqual((nvim / ".git/config").read_text(), "existing repository")
        self.assertFalse((nvim / "init.lua").exists())
        self.assertTrue((nvim / "lua/plugins/theme.lua").exists())

    def test_lazyvim_missing_external_is_retryable_and_copies_only_tracked_files(self):
        nvim = self.home / ".config/nvim"
        checkout = self.external / "lazyvim-starter"
        checkout.rename(self.home / "offline")
        self.mise("dot", "apply", success=False)
        self.assertFalse(nvim.exists())
        (self.home / "offline").rename(checkout)
        self.mise("dot", "apply")
        self.assertTrue((nvim / "init.lua").is_file())
        self.assertFalse((nvim / "untracked").exists())

    def test_bootstrap_selects_zsh_in_preview_and_runs_completion_dependency(self):
        before = json.loads(self.mise("bootstrap", "user", "status", "--json").stdout)
        self.assertEqual(before["login_shell"]["shell"], "/bin/zsh")
        self.mise("bootstrap", "--only", "user", "--dry-run")
        after = json.loads(self.mise("bootstrap", "user", "status", "--json").stdout)
        self.assertEqual(after["login_shell"]["current"], before["login_shell"]["current"])
        self.env["PATH"] = str(Path(MISE).parent) + os.pathsep + self.env["PATH"]
        self.mise("run", "--skip-tools", "bootstrap")
        output = self.home / ".local/share/zsh/site-functions/_mise"
        self.assertTrue(output.read_text().startswith("#compdef mise"))

    def test_native_completion_install_repeats_and_preserves_foreign_file(self):
        self.env["PATH"] = str(Path(MISE).parent) + os.pathsep + self.env["PATH"]
        output = self.home / ".local/share/zsh/site-functions/_mise"
        self.mise("run", "--skip-tools", "completions")
        original = output.read_bytes()
        self.assertTrue(original.startswith(b"#compdef mise"))
        if shutil.which("zsh"):
            result = subprocess.run(["zsh", "-n", str(output)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
        self.mise("run", "--skip-tools", "completions")
        self.assertEqual(output.read_bytes(), original)
        output.write_text("foreign completion\n")
        self.mise("run", "--skip-tools", "completions", success=False)
        self.assertEqual(output.read_text(), "foreign completion\n")


if __name__ == "__main__":
    unittest.main()

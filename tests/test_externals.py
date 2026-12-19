import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from mise_fixture import MISE, REPO, STARTER_FILES, external_fixtures, isolated_env, put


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
        self.external = external_fixtures(self.home)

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
        for name in ("karpathy-guidelines", "fix-merge-conflicts",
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

    def test_migration_lists_then_backs_up_only_conflicting_copies(self):
        skills = self.home / ".agents/skills"
        for name in ("local", "alpha", "karpathy-guidelines"):
            put(skills / name / "SKILL.md", f"local {name}")
        cmd = ["bash", str(REPO / "scripts/migrate-skills.sh")]
        preview = subprocess.run(cmd, cwd=self.home, env=self.env, check=True,
                                 capture_output=True, text=True)
        self.assertIn("alpha", preview.stdout)
        self.assertIn("karpathy-guidelines", preview.stdout)
        self.assertEqual((skills / "alpha/SKILL.md").read_text(), "local alpha")
        subprocess.run(cmd + ["--backup"], cwd=self.home, env=self.env,
                       check=True, capture_output=True)
        self.mise("dot", "apply")
        subprocess.run(cmd + ["--backup"], cwd=self.home, env=self.env,
                       check=True, capture_output=True)
        backup, = (self.home / ".local/share").glob("skills-backup.*")
        self.assertEqual((backup / "alpha/SKILL.md").read_text(), "local alpha")
        self.assertEqual((backup / "karpathy-guidelines/SKILL.md").read_text(), "local karpathy-guidelines")
        self.assertEqual((skills / "local/SKILL.md").read_text(), "local local")
        self.assertTrue((skills / "alpha/SKILL.md").is_symlink())
        self.assertTrue((skills / "karpathy-guidelines").is_symlink())

    def test_edited_managed_copy_is_preserved_without_a_terminal(self):
        self.mise("dot", "apply")
        target = self.home / ".zshrc"
        target.write_text("local shell edit\n")
        self.mise("dot", "apply", success=False)
        self.assertEqual(target.read_text(), "local shell edit\n")

    def test_lazyvim_seeds_missing_files_and_preserves_edits_and_generated_files(self):
        self.mise("dot", "apply")
        nvim = self.home / ".config/nvim"
        for name in STARTER_FILES:
            self.assertEqual((nvim / name).read_text(), f"starter {name}\n")
            put(self.external / "lazyvim-starter" / name, "upstream changed\n")
        put(nvim / "init.lua", "local edit")
        put(nvim / "lazy-lock.json", "generated")
        (nvim / "lua/config/options.lua").unlink()
        self.mise("dot", "apply")
        self.mise("dot", "apply")
        self.assertEqual((nvim / "init.lua").read_text(), "local edit")
        self.assertEqual((nvim / "lazy-lock.json").read_text(), "generated")
        self.assertEqual((nvim / "lua/config/options.lua").read_text(), "upstream changed\n")
        for name in STARTER_FILES:
            if name not in ("init.lua", "lua/config/options.lua"):
                self.assertEqual((nvim / name).read_text(), f"starter {name}\n")
        self.assertEqual((nvim / "lua/plugins/theme.lua").read_bytes(),
                         (REPO / "files/neovim/theme.lua").read_bytes())

    def test_bootstrap_selects_zsh_in_preview_and_runs_completion_dependency(self):
        before = json.loads(self.mise("bootstrap", "user", "status", "--json").stdout)
        self.assertEqual(before["login_shell"]["shell"], "zsh")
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

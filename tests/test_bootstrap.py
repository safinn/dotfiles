import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from mise_fixture import MISE, REPO, isolated_env, copy_config, external_fixtures

AUR_SETUP = REPO / "scripts/setup-aur.sh"


class BootstrapTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="mise-bootstrap-test-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.home = self.root / "home"
        self.home.mkdir()
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.env = self.environment(self.home)

    def environment(self, home):
        env = isolated_env(home)
        env.pop("MISE_AUTO_ENV")
        env.pop("MISE_NO_HOOKS")
        env["PATH"] = str(self.bin) + os.pathsep + os.environ["PATH"]
        return env

    def executable(self, name, content):
        path = self.bin / name
        path.write_text("#!/bin/sh\n" + content + "\n")
        path.chmod(0o755)

    def commit_fixture(self, source):
        for args in (["init", "--quiet"], ["add", "."],
                     ["-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                      "commit", "--quiet", "-m", "fixture"]):
            subprocess.run(["git", "-C", str(source), *args], env=self.env, check=True)

    def source_repo(self):
        source = self.root / "source"
        source.mkdir()
        (source / "config.toml").write_text('''[dotfiles]
"~/.config/fnox/config.toml" = { source = "fnox.toml", mode = "copy" }
"~/.secret" = { mode = "fnox", depends = ["~/.config/fnox/config.toml"] }
''')
        (source / "fnox.toml").write_text("fixture")
        self.commit_fixture(source)
        return source

    @unittest.skipUnless(MISE and shutil.which("git"), "mise and git are required")
    def test_adopt_saves_profile_and_orders_fnox_config(self):
        source = self.source_repo()
        self.executable("fnox", '[ -f "$HOME/.config/fnox/config.toml" ] || exit 2\nprintf mock-secret')
        for scope in ("personal", "work"):
            with self.subTest(scope=scope):
                home = self.root / scope
                home.mkdir()
                env = self.environment(home)
                cmd = [MISE, "-E", scope, "bootstrap", "--adopt", str(source),
                       "--save-env", "--only", "dotfiles", "--yes"]
                result = subprocess.run(cmd, cwd=home, capture_output=True, text=True, env=env)
                self.assertEqual(result.returncode, 0, result.stderr)
                config = home / ".config/mise"
                self.assertTrue((config / ".git").is_dir())
                self.assertEqual((config / "miserc.local.toml").read_text(), f'env = ["{scope}"]\n')
                self.assertEqual((home / ".config/fnox/config.toml").read_text(), "fixture")
                self.assertEqual((home / ".secret").read_text(), "mock-secret")
                repeat = subprocess.run(cmd, cwd=home, capture_output=True, text=True, env=env)
                self.assertEqual(repeat.returncode, 0, repeat.stderr)
                self.assertEqual((home / ".secret").read_text(), "mock-secret")

    def test_non_arch_skips_aur(self):
        self.executable("sudo", "exit 17")
        subprocess.run(["/bin/sh", str(AUR_SETUP)], env={**self.env, "PATH": str(self.bin)}, check=True)

    @unittest.skipUnless(MISE and shutil.which("git"), "mise and git are required")
    def test_launcher_adopts_real_layout_and_remembers_profile(self):
        source = self.root / "layout"
        copy_config(source)
        self.executable("op", 'echo called >> "$HOME/auth"; exit 1')
        self.executable("fnox", 'echo called >> "$HOME/auth"; printf mock')
        external_fixtures(self.home, self.env)
        self.commit_fixture(source)
        env = {**self.env, "DOTFILES_REPO": str(source)}
        cmd = ["/bin/bash", str(REPO / "bootstrap.sh"), "work", "--only", "accounts", "--yes"]
        # An empty phase exercises real adoption without touching host packages.
        result = subprocess.run(cmd, cwd=self.home, env=env, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.home / "auth").exists())
        applied = subprocess.run([MISE, "dot", "apply"], cwd=self.home, env=env, text=True, capture_output=True)
        self.assertEqual(applied.returncode, 0, applied.stderr)
        self.assertTrue((self.home / ".ssh/git-signing.pub").exists())
        self.assertFalse((self.home / ".ssh/private-hosts").exists())
        self.assertIn("Employee", (self.home / ".config/fnox/config.toml").read_text())
        self.assertTrue((self.home / ".config/git/signing-os").exists())

    def test_arch_helper_install_is_skipped_when_yay_exists(self):
        self.executable("pacman", "exit 0")
        self.executable("yay", "exit 0")
        self.executable("sudo", 'echo invoked >> "$HOME/sudo.log"')
        subprocess.run(["sh", str(AUR_SETUP)], env=self.env, check=True)
        self.assertFalse((self.home / "sudo.log").exists())

    @unittest.skipUnless(MISE and shutil.which("git"), "mise and git are required")
    def test_update_applies_new_configuration_in_the_same_invocation(self):
        source = self.source_repo()
        self.executable("fnox", 'printf mock-secret')
        command = [MISE, "bootstrap", "--adopt", str(source),
                   "--only", "dotfiles", "--yes"]
        first = subprocess.run(command, cwd=self.home, env=self.env, capture_output=True, text=True)
        self.assertEqual(first.returncode, 0, first.stderr)
        config = source / "config.toml"
        config.write_text('[dotfiles]\n"~/.updated" = { source = "updated", mode = "copy" }\n')
        (config.parent / "updated").write_text("new configuration")
        subprocess.run(["git", "-C", str(source), "add", "."], env=self.env, check=True)
        subprocess.run(["git", "-C", str(source), "-c", "user.name=Test", "-c",
                        "user.email=test@example.invalid", "-c", "commit.gpgsign=false",
                        "commit", "--quiet", "-m", "new configuration"], env=self.env, check=True)
        updated = subprocess.run(command + ["--update"], cwd=self.home, env=self.env,
                                 capture_output=True, text=True)
        self.assertEqual(updated.returncode, 0, updated.stderr)
        self.assertEqual((self.home / ".updated").read_text(), "new configuration")

    def test_arch_helper_is_built_when_missing(self):
        self.executable("pacman", "exit 0")
        self.executable("sudo", 'echo "$*" >> "$HOME/sudo.log"')
        self.executable("git", 'mkdir -p "$3"')
        self.executable("makepkg", 'echo "$*" >> "$HOME/makepkg.log"')
        for name in ("mkdir", "mktemp", "rm"):
            (self.bin / name).symlink_to(shutil.which(name))
        subprocess.run(["/bin/sh", str(AUR_SETUP)], env={**self.env, "PATH": str(self.bin)}, check=True)
        self.assertIn("base-devel git", (self.home / "sudo.log").read_text())
        self.assertIn("-si --noconfirm", (self.home / "makepkg.log").read_text())


if __name__ == "__main__":
    unittest.main()

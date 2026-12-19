import errno
import json
import os
from pathlib import Path
import pty
import select
import subprocess
import tempfile
import time
import unittest

from mise_fixture import REPO, isolated_env, put

LAUNCHER = REPO / "bootstrap.sh"
TOKEN = "private-$(touch token-was-evaluated)"


class LauncherTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="mise-launcher-")
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name)
        self.bin = self.home / "bin"
        self.bin.mkdir()
        self.env = isolated_env(self.home)
        self.env.update({"PATH": str(self.bin) + ":/usr/bin:/bin", "TEST_TOKEN": TOKEN})
        self.mock("mise", '''
import json, os, pathlib, shutil, sys
home = pathlib.Path(os.environ["HOME"])
args = sys.argv[1:]
with (home / "calls").open("a") as log:
    log.write(json.dumps(["mise", args]) + "\\n")
if args == ["--version"]:
    print((home / "version").read_text() if (home / "version").exists() else "2026.12.7")
elif args[0] == "self-update":
    if os.environ.get("UPDATE_FAIL"): sys.exit(7)
    (home / "version").write_text("2026.12.7")
elif args[0] == "env":
    assert os.environ.get("MISE_NO_CONFIG") == "1"
    print("export PREPARED=yes")
    sys.exit(int(os.environ.get("ENV_STATUS", "0")))
else:
    assert "MISE_NO_CONFIG" not in os.environ
    assert pathlib.Path(shutil.which("mise")).resolve() == pathlib.Path(sys.argv[0]).resolve()
    (home / "bootstrap").write_text(json.dumps({"argv": args, "session": os.environ.get("OP_SESSION") == os.environ["TEST_TOKEN"], "prepared": os.environ.get("PREPARED"), "terminal": os.isatty(0)}))
    sys.exit(int(os.environ.get("BOOTSTRAP_STATUS", "0")))
''')
        self.mock("op", '''
import json, os, pathlib, sys
home = pathlib.Path(os.environ["HOME"])
args = sys.argv[1:]
with (home / "calls").open("a") as log:
    log.write(json.dumps(["op", args]) + "\\n")
state = os.environ.get("AUTH_STATE", "valid")
if args == ["whoami"]:
    sys.exit(0 if state == "valid" or (home / "signed-in").exists() else 1)
if args == ["account", "list", "--format=json"]:
    print("[]" if state == "unregistered" else '[{"account_uuid":"fixture"}]')
    sys.exit(int(os.environ.get("LIST_STATUS", "0")))
assert args in (["account", "add", "--signin", "--raw"], ["signin", "--raw"])
print("Password: ", end="", file=sys.stderr, flush=True)
assert input() == "fixture-password"
if os.environ.get("AUTH_STATUS"): sys.exit(int(os.environ["AUTH_STATUS"]))
(home / "signed-in").touch()
if not os.environ.get("DESKTOP_AUTH"): print(os.environ["TEST_TOKEN"])
''')
        self.mock("curl", '''
import os, pathlib, sys
home = pathlib.Path(os.environ["HOME"])
(home / "curl-called").touch()
if os.environ.get("CURL_STATUS"): sys.exit(int(os.environ["CURL_STATUS"]))
pathlib.Path(sys.argv[sys.argv.index("-o")+1]).write_text(''' + repr('''#!/bin/sh
[ "$MISE_VERSION" = v2026.12.7 ] || exit 3
mkdir -p "$(dirname "$MISE_INSTALL_PATH")"
cp "$HOME/bin/mise-template" "$MISE_INSTALL_PATH"
''') + ''')
''')

    def mock(self, name, code):
        path = self.bin / name
        put(path, "#!/usr/bin/python3\n" + code)
        path.chmod(0o755)

    def calls(self):
        path = self.home / "calls"
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    def run_launcher(self, *args, **env):
        return subprocess.run(["/bin/bash", str(LAUNCHER), *args], cwd=self.home,
                              env={**self.env, **env}, capture_output=True, text=True,
                              start_new_session=True, timeout=15)

    def piped_terminal(self, **env):
        read_fd, write_fd = os.pipe()
        script = LAUNCHER.read_bytes()
        pid, terminal = pty.fork()
        if pid == 0:
            os.close(write_fd)
            os.dup2(read_fd, 0)
            os.close(read_fd)
            os.chdir(self.home)
            os.execve("/bin/bash", ["bash", "-x", "-s", "--", "work", "--update"], {**self.env, **env})
        os.close(read_fd)
        os.write(write_fd, script)
        os.close(write_fd)
        output = b""
        sent = False
        deadline = time.monotonic() + 15
        try:
            while time.monotonic() < deadline:
                ready, _, _ = select.select([terminal], [], [], 0.2)
                if not ready:
                    continue
                try:
                    data = os.read(terminal, 65536)
                except OSError as error:
                    if error.errno == errno.EIO:
                        break
                    raise
                if not data:
                    break
                output += data
                if b"Password: " in output and not sent:
                    os.write(terminal, b"fixture-password\n")
                    sent = True
            else:
                os.kill(pid, 9)
                self.fail("piped terminal setup timed out")
        finally:
            os.close(terminal)
            _, status = os.waitpid(pid, 0)
        return os.waitstatus_to_exitcode(status), output.decode()

    def test_valid_auth_forwards_arguments_environment_and_exit_status(self):
        result = self.run_launcher("personal", "--only", "dotfiles", "--update",
                                   BOOTSTRAP_STATUS="23", MISE_NO_CONFIG="1")
        self.assertEqual(result.returncode, 23, result.stderr)
        recorded = json.loads((self.home / "bootstrap").read_text())
        self.assertEqual(recorded["argv"], ["-E", "personal", "bootstrap", "--adopt",
                         "safinn/dotfiles", "--save-env", "--only", "dotfiles", "--update"])
        self.assertEqual(recorded["prepared"], "yes")
        self.assertEqual([args for tool, args in self.calls() if tool == "op"], [["whoami"]])

    def test_non_dotfile_runs_skip_authentication(self):
        for flags in (["--only", "packages,tools"], ["--only=packages", "--only", "tools"],
                      ["--skip", "repos,dotfiles"], ["--skip=dotfiles"], ["--only", "tools"]):
            with self.subTest(flags=flags):
                result = self.run_launcher("work", *flags, AUTH_STATE="expired")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertFalse(any(tool == "op" or args[0] == "env" for tool, args in self.calls()))
        result = self.run_launcher("personal", "--only", "packages", "--only=dotfiles",
                                   AUTH_STATE="expired")
        self.assertIn("needs a terminal", result.stderr)

    def test_piped_script_uses_terminal_and_keeps_raw_session_private(self):
        for state, command, desktop in (("unregistered", ["account", "add", "--signin", "--raw"], ""),
                                        ("expired", ["signin", "--raw"], ""),
                                        ("expired", ["signin", "--raw"], "1")):
            with self.subTest(state=state, desktop=desktop):
                for path in ("calls", "signed-in", "bootstrap"):
                    (self.home / path).unlink(missing_ok=True)
                code, output = self.piped_terminal(AUTH_STATE=state, DESKTOP_AUTH=desktop)
                self.assertEqual(code, 0, output)
                self.assertNotIn(TOKEN, output)
                self.assertFalse((self.home / "token-was-evaluated").exists())
                self.assertEqual(sum(args == command for tool, args in self.calls() if tool == "op"), 1)
                recorded = json.loads((self.home / "bootstrap").read_text())
                self.assertEqual(recorded["session"], not bool(desktop))
                self.assertTrue(recorded["terminal"])

    def test_failures_prevent_bootstrap_and_auth_without_terminal_is_actionable(self):
        for extra, expected in (({"ENV_STATUS": "4"}, 4), ({"AUTH_STATE": "expired", "LIST_STATUS": "5"}, 5),
                                ({"AUTH_STATE": "expired"}, 1)):
            with self.subTest(extra=extra):
                result = self.run_launcher("personal", **extra)
                self.assertEqual(result.returncode, expected, result.stderr)
                self.assertFalse((self.home / "bootstrap").exists())
                if expected == 1:
                    self.assertIn("needs a terminal", result.stderr)
        code, output = self.piped_terminal(AUTH_STATE="expired", AUTH_STATUS="8")
        self.assertEqual(code, 8, output)
        self.assertFalse((self.home / "bootstrap").exists())

    def test_profile_help_and_preview_have_no_prerequisite_or_auth_effects(self):
        self.assertEqual(self.run_launcher("invalid").returncode, 2)
        self.assertEqual(self.run_launcher("--help").returncode, 0)
        self.assertEqual(self.calls(), [])
        self.assertEqual(self.run_launcher("personal", "--dry-run", AUTH_STATE="expired").returncode, 0)
        self.assertFalse(any(tool == "op" or args[0] == "env" for tool, args in self.calls()))
        (self.bin / "mise").rename(self.bin / "mise-template")
        result = self.run_launcher("work", "-n")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.home / "curl-called").exists())

    def test_engine_install_upgrade_newer_retention_and_failures(self):
        version = self.home / "version"
        version.write_text("2027.1.1")
        self.assertEqual(self.run_launcher("personal").returncode, 0)
        self.assertFalse(any(args[0] == "self-update" for tool, args in self.calls()))
        version.write_text("2026.11.6")
        self.assertNotEqual(self.run_launcher("personal", "--dry-run").returncode, 0)
        self.assertEqual(version.read_text(), "2026.11.6")
        result = self.run_launcher("work")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(["mise", ["self-update", "2026.12.7", "--no-plugins", "--yes"]], self.calls())
        version.write_text("2026.11.6")
        (self.home / "bootstrap").unlink()
        self.assertNotEqual(self.run_launcher("work", UPDATE_FAIL="1").returncode, 0)
        self.assertFalse((self.home / "bootstrap").exists())
        version.unlink()
        (self.bin / "mise").rename(self.bin / "mise-template")
        self.assertEqual(self.run_launcher("personal", CURL_STATUS="9").returncode, 9)
        self.assertFalse((self.home / ".local/bin/mise").exists())
        result = self.run_launcher("personal")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.home / ".local/bin/mise").exists())
        (self.home / "curl-called").unlink()
        self.assertEqual(self.run_launcher("work").returncode, 0)
        self.assertFalse((self.home / "curl-called").exists())


if __name__ == "__main__":
    unittest.main()

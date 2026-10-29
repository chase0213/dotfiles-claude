"""Exercise install.sh without touching real Claude Code settings."""

from pathlib import Path
import os
import stat
import subprocess
import tempfile
import unittest


SOURCE = Path(__file__).resolve().parents[1]


def snapshot(root):
    """Record entries without following links, including dangling symlinks."""
    result = {}
    for current, directories, files in os.walk(root, followlinks=False):
        for name in directories + files:
            path = Path(current) / name
            info = path.lstat()
            mode = stat.S_IMODE(info.st_mode)
            if path.is_symlink():
                value = ("link", mode, os.readlink(path))
            elif path.is_dir():
                value = ("directory", mode)
            else:
                value = ("file", mode, path.read_bytes())
            result[str(path.relative_to(root))] = value
    return result


class InstallerTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="claude-install-test-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.repo = self.root / "repo"
        self.local = self.root / "local"
        (self.repo / "agents").mkdir(parents=True)
        (self.repo / "commands").mkdir()
        (self.repo / "skills" / "demo").mkdir(parents=True)
        self.local.mkdir()

        script = (SOURCE / "install.sh").read_text()
        (self.repo / "install.sh").write_text(
            script.replace("$HOME", "$INSTALL_TEST_ROOT")
        )
        (self.repo / "CLAUDE.md").write_text("# Fixture instructions\n")
        (self.repo / "settings.json").write_text('{"fixture": true}\n')
        (self.repo / "agents" / "demo.md").write_text("# Fixture agent\n")
        (self.repo / "commands" / "demo.md").write_text("# Fixture command\n")
        (self.repo / "skills" / "demo" / "SKILL.md").write_text("# Fixture skill\n")
        self.config = self.local / ".claude"

    def install(self, *args):
        env = dict(os.environ, INSTALL_TEST_ROOT=str(self.local))
        return subprocess.run(
            ["sh", str(self.repo / "install.sh"), *args],
            env=env,
            text=True,
            capture_output=True,
            timeout=15,
        )

    def assert_success(self, result):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def assert_rejected_without_writes(self, *args):
        before = snapshot(self.root)
        result = self.install(*args)
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(snapshot(self.root), before, result.stdout + result.stderr)

    def assert_managed_links(self):
        expected = (
            (self.repo / "CLAUDE.md", self.config / "CLAUDE.md"),
            (self.repo / "settings.json", self.config / "settings.json"),
            (self.repo / "agents" / "demo.md", self.config / "agents" / "demo.md"),
            (self.repo / "commands" / "demo.md", self.config / "commands" / "demo.md"),
            (self.repo / "skills" / "demo", self.config / "skills" / "demo"),
        )
        for source, destination in expected:
            self.assertTrue(destination.is_symlink(), str(destination))
            self.assertEqual(os.readlink(destination), str(source))

    def test_fresh_install_links_all_managed_entries(self):
        self.assert_success(self.install())
        self.assert_managed_links()

    def test_repeated_install_is_idempotent(self):
        self.assert_success(self.install())
        before = snapshot(self.root)
        self.assert_success(self.install())
        self.assertEqual(snapshot(self.root), before)

    def test_conflict_rejects_everything_before_writes(self):
        self.config.mkdir()
        (self.config / "settings.json").write_text("local settings\n")
        self.assert_rejected_without_writes()

    def test_force_backs_up_conflict_before_linking(self):
        self.config.mkdir()
        destination = self.config / "CLAUDE.md"
        destination.write_text("local instructions\n")
        self.assert_success(self.install("--force"))
        backups = list(self.config.glob("CLAUDE.md.bak.*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(), "local instructions\n")
        self.assert_managed_links()

    def test_force_backs_up_existing_skill_directory(self):
        destination = self.config / "skills" / "demo"
        destination.mkdir(parents=True)
        (destination / "local.txt").write_text("keep me\n")
        self.assert_success(self.install("--force"))
        backups = list(destination.parent.glob("demo.bak.*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual((backups[0] / "local.txt").read_text(), "keep me\n")
        self.assert_managed_links()

    def test_dangling_link_requires_force_and_is_backed_up(self):
        self.config.mkdir()
        destination = self.config / "settings.json"
        old_target = self.root / "missing-settings.json"
        destination.symlink_to(old_target)
        self.assert_rejected_without_writes()
        self.assert_success(self.install("--force"))
        backups = list(self.config.glob("settings.json.bak.*"))
        self.assertEqual(len(backups), 1)
        self.assertTrue(backups[0].is_symlink())
        self.assertEqual(os.readlink(backups[0]), str(old_target))
        self.assert_managed_links()

    def test_non_directory_parent_is_rejected_even_with_force(self):
        self.config.mkdir()
        (self.config / "skills").write_text("not a directory\n")
        for args in ((), ("--force",)):
            with self.subTest(args=args):
                self.assert_rejected_without_writes(*args)

    def test_missing_source_is_rejected_before_writes(self):
        (self.repo / "settings.json").unlink()
        self.assert_rejected_without_writes()

    def test_unknown_option_is_rejected_before_writes(self):
        self.assert_rejected_without_writes("--unknown")


if __name__ == "__main__":
    unittest.main(verbosity=2)

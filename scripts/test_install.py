"""Exercise install.sh without touching real Claude Code settings."""

from pathlib import Path
import os
import stat
import subprocess
import tempfile
import unittest


SOURCE = Path(__file__).resolve().parents[1]
EXAMPLE = b'{"attribution": {"commit": "", "pr": ""}}\n'
LOCAL_SETTINGS = b'{"local": true}\n'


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
        (self.repo / "skills" / "demo").mkdir(parents=True)
        self.local.mkdir()

        script = (SOURCE / "install.sh").read_text(encoding="utf-8")
        (self.repo / "install.sh").write_text(
            script.replace("$HOME", "$INSTALL_TEST_ROOT"),
            encoding="utf-8",
        )
        (self.repo / "CLAUDE.md").write_text("# Fixture instructions\n", encoding="utf-8")
        (self.repo / "settings.example.json").write_bytes(EXAMPLE)
        (self.repo / "agents" / "demo.md").write_text("# Fixture agent\n", encoding="utf-8")
        (self.repo / "skills" / "demo" / "SKILL.md").write_text("# Fixture skill\n", encoding="utf-8")
        self.config = self.local / ".claude"
        self.settings = self.config / "settings.json"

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
            (self.repo / "agents" / "demo.md", self.config / "agents" / "demo.md"),
            (self.repo / "skills" / "demo", self.config / "skills" / "demo"),
        )
        for source, destination in expected:
            self.assertTrue(destination.is_symlink(), str(destination))
            self.assertEqual(os.readlink(destination), str(source))

    def assert_regular_settings(self, content, mode=0o600):
        self.assertFalse(self.settings.is_symlink())
        self.assertTrue(stat.S_ISREG(self.settings.lstat().st_mode))
        self.assertEqual(self.settings.read_bytes(), content)
        self.assertEqual(stat.S_IMODE(self.settings.stat().st_mode), mode)

    def test_fresh_install_creates_private_regular_settings_and_links(self):
        self.assert_success(self.install())
        self.assert_regular_settings(EXAMPLE)
        self.assert_managed_links()

    def test_repeated_install_is_idempotent(self):
        self.assert_success(self.install())
        before = snapshot(self.root)
        inode = self.settings.stat().st_ino
        self.assert_success(self.install())
        self.assertEqual(snapshot(self.root), before)
        self.assertEqual(self.settings.stat().st_ino, inode)

    def test_regular_settings_preserved_with_and_without_force(self):
        self.config.mkdir()
        self.settings.write_bytes(LOCAL_SETTINGS)
        self.settings.chmod(0o640)
        inode = self.settings.stat().st_ino
        for args in ((), ("--force",)):
            with self.subTest(args=args):
                self.assert_success(self.install(*args))
                self.assert_regular_settings(LOCAL_SETTINGS, 0o640)
                self.assertEqual(self.settings.stat().st_ino, inode)
                self.assertFalse(list(self.config.glob("settings.json.bak.*")))

    def test_owned_live_settings_link_migrates_to_regular_file(self):
        self.config.mkdir()
        target = self.repo / "settings.json"
        target.write_bytes(LOCAL_SETTINGS)
        self.settings.symlink_to(target)
        self.assert_success(self.install())
        self.assert_regular_settings(LOCAL_SETTINGS)
        backups = list(self.config.glob("settings.json.bak.*"))
        self.assertEqual(len(backups), 1)
        self.assertTrue(backups[0].is_symlink())
        self.assertEqual(os.readlink(backups[0]), str(target))
        self.assert_managed_links()

    def test_owned_dangling_settings_link_is_rejected_even_with_force(self):
        self.config.mkdir()
        self.settings.symlink_to(self.repo / "settings.json")
        for args in ((), ("--force",)):
            with self.subTest(args=args):
                self.assert_rejected_without_writes(*args)

    def test_foreign_settings_link_is_rejected_even_with_force(self):
        self.config.mkdir()
        target = self.root / "foreign-settings.json"
        target.write_bytes(LOCAL_SETTINGS)
        self.settings.symlink_to(target)
        for args in ((), ("--force",)):
            with self.subTest(args=args):
                self.assert_rejected_without_writes(*args)

    def test_conflict_rejects_everything_before_writes(self):
        self.config.mkdir()
        (self.config / "CLAUDE.md").write_text("local instructions\n", encoding="utf-8")
        self.assert_rejected_without_writes()

    def test_force_backs_up_conflict_before_linking(self):
        self.config.mkdir()
        destination = self.config / "CLAUDE.md"
        destination.write_text("local instructions\n", encoding="utf-8")
        self.assert_success(self.install("--force"))
        backups = list(self.config.glob("CLAUDE.md.bak.*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(encoding="utf-8"), "local instructions\n")
        self.assert_managed_links()

    def test_force_backs_up_existing_skill_directory(self):
        destination = self.config / "skills" / "demo"
        destination.mkdir(parents=True)
        (destination / "local.txt").write_text("keep me\n", encoding="utf-8")
        self.assert_success(self.install("--force"))
        backups = list(destination.parent.glob("demo.bak.*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual((backups[0] / "local.txt").read_text(encoding="utf-8"), "keep me\n")
        self.assert_managed_links()

    def test_non_directory_parent_is_rejected_even_with_force(self):
        self.config.mkdir()
        (self.config / "skills").write_text("not a directory\n", encoding="utf-8")
        for args in ((), ("--force",)):
            with self.subTest(args=args):
                self.assert_rejected_without_writes(*args)

    def test_missing_template_is_rejected_before_writes(self):
        (self.repo / "settings.example.json").unlink()
        self.assert_rejected_without_writes()

    def test_unknown_option_is_rejected_before_writes(self):
        self.assert_rejected_without_writes("--unknown")


if __name__ == "__main__":
    unittest.main(verbosity=2)

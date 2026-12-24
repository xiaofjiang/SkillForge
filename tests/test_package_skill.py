import contextlib
import importlib
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import zipfile


ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "scripts"))


class PackageSkillTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.skill = self.root / "student-fixture"
        self.skill.mkdir()
        self.output = self.root / "out"
        self.target = self.output / f"{self.skill.name}.skill"
        self.put("SKILL.md", "---\nname: lantern-fixture\ndescription: Sorts lantern notes.\n---\n")
        self.module = importlib.import_module("package_skill")

    def put(self, relative, content="synthetic fixture"):
        path = self.skill / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def run_cli(self, *args, cwd=None):
        return subprocess.run(
            [sys.executable, str(Path(self.module.__file__).resolve()), *map(str, args)],
            cwd=cwd or self.root, text=True, capture_output=True,
        )

    def test_preview_and_confirm_show_same_lists_and_archive_exact_files(self):
        included = ["SKILL.md", "README.txt", "LICENSE", "references/statement.md",
                    "scripts/tokenizer.py", "assets/database.png",
                    "assets/sub/lantern.png"]
        for name in included:
            if name != "SKILL.md":
                self.put(name)
        for name in ["loose.txt", "other/note.md", ".git/config", ".git/token.txt",
                     "scripts/.private/value.txt", "scripts/__pycache__/token.pyc",
                     "references/.notes"]:
            self.put(name)
        preview = self.run_cli(self.skill, self.output)
        self.assertEqual(preview.returncode, 0, preview.stdout + preview.stderr)
        self.assertFalse(self.output.exists())
        self.assertIn("Nothing was written", preview.stdout)
        self.assertIn("--confirm", preview.stdout)
        confirmed = self.run_cli("--confirm", self.skill, self.output)
        self.assertEqual(confirmed.returncode, 0, confirmed.stdout + confirmed.stderr)
        self.assertEqual(preview.stdout.splitlines()[:-1], confirmed.stdout.splitlines()[:-1])
        for relative in [*included, ".git", "scripts/.private", "scripts/__pycache__",
                         "references/.notes", "loose.txt", "other/note.md"]:
            self.assertIn(relative, preview.stdout)
        for relative in [".git/config", ".git/token.txt", ".private/value.txt", "__pycache__/token.pyc"]:
            self.assertNotIn(relative, preview.stdout)
        with zipfile.ZipFile(self.target) as archive:
            self.assertEqual(sorted(archive.namelist()),
                             sorted(f"{self.skill.name}/{p}" for p in included))

    def test_private_names_refuse_even_when_files_would_be_left_out(self):
        names = ["references/students/a.md", "student-list.json", "scripts/apiToken.txt", "scripts/HTTPToken.txt",
                 "state/x.json", "ignored/Team.CLIENTS.md", "assets/lantern.PEM",
                 "references/lock.key", "assets/lantern.p12", "scripts/roster2.csv",
                 "references/studentlist.md", "references/STUDENTnames.csv", "scripts/SECRETs.txt", "scripts/creds.json", "assets/id_rsa"]
        for name in names:
            self.put(name)
        expected = ["references/students", "state", *names[1:4], *names[5:]]
        for flags in ((), ("--confirm",)):
            with self.subTest(flags=flags):
                response = self.run_cli(self.skill, self.output, *flags)
                self.assertEqual(response.returncode, 1, response.stdout + response.stderr)
                self.assertFalse(self.output.exists())
                for name in expected:
                    self.assertIn(name, response.stdout)
                self.assertIn("move these out of the skill", response.stdout)

    def test_outside_links_refuse_even_in_excluded_paths(self):
        outside = self.root / "outside"
        outside.mkdir()
        (outside / "note.md").write_text("synthetic fixture", encoding="utf-8")
        self.put("references/note.md")
        (self.skill / "references" / "alias.md").symlink_to(outside / "note.md")
        (self.skill / "other").symlink_to(outside, target_is_directory=True)
        self.put(".hidden/note.md")
        (self.skill / ".hidden" / "alias.md").symlink_to(outside / "note.md")
        for flags in ((), ("--confirm",)):
            with self.subTest(flags=flags):
                response = self.run_cli(self.skill, self.output, *flags)
                self.assertEqual(response.returncode, 1, response.stdout + response.stderr)
                self.assertFalse(self.output.exists())
                for name in ("references/alias.md", "other", ".hidden/alias.md"):
                    self.assertIn(name, response.stdout)

    def test_inside_output_refuses_including_default_and_resolved_alias(self):
        alias = self.root / "alias"
        alias.symlink_to(self.skill, target_is_directory=True)
        child = self.skill / "references"
        child.mkdir()
        cases = [(self.root, (self.skill, self.skill)),
                 (self.root, (self.skill, alias / "dist")),
                 (child, (self.skill,))]
        for cwd, args in cases:
            for flags in ((), ("--confirm",)):
                with self.subTest(cwd=cwd, args=args, flags=flags):
                    response = self.run_cli(*args, *flags, cwd=cwd)
                    self.assertEqual(response.returncode, 1, response.stdout + response.stderr)
                    self.assertFalse((self.skill / "dist").exists())
                    self.assertEqual(list(self.skill.rglob("*.skill")), [])

    def test_confirm_rechecks_validation_and_names_after_preview(self):
        preview = self.run_cli(self.skill, self.output)
        self.assertEqual(preview.returncode, 0, preview.stdout + preview.stderr)
        self.put("SKILL.md", "missing frontmatter")
        invalid = self.run_cli(self.skill, self.output, "--confirm")
        self.assertEqual(invalid.returncode, 1, invalid.stdout + invalid.stderr)
        self.assertIn("Validation failed", invalid.stdout)
        self.put("SKILL.md", "---\nname: lantern-fixture\ndescription: Sorts lantern notes.\n---\n")
        self.put("extras/ApiPassword.txt")
        private = self.run_cli(self.skill, self.output, "--confirm")
        self.assertEqual(private.returncode, 1, private.stdout + private.stderr)
        self.assertIn("extras/ApiPassword.txt", private.stdout)
        self.assertFalse(self.output.exists())

    def test_write_error_preserves_old_archive_and_cleans_partial_archive(self):
        self.output.mkdir()
        self.put("references/lantern.md")
        original_write = zipfile.ZipFile.write

        def fail_second_file(archive, file, *args, **kwargs):
            if archive.namelist():
                raise OSError("fixture write failure")
            return original_write(archive, file, *args, **kwargs)

        for with_existing in (True, False):
            with self.subTest(with_existing=with_existing):
                if with_existing:
                    self.target.write_bytes(b"existing package")
                else:
                    self.target.unlink(missing_ok=True)
                with mock.patch.object(sys, "argv", ["package_skill.py", str(self.skill),
                                                    str(self.output), "--confirm"]), \
                        mock.patch.object(zipfile.ZipFile, "write", fail_second_file), \
                        contextlib.redirect_stdout(io.StringIO()):
                    with self.assertRaises(SystemExit) as exit_error:
                        self.module.main()
                self.assertEqual(exit_error.exception.code, 1)
                if with_existing:
                    self.assertEqual(self.target.read_bytes(), b"existing package")
                self.assertEqual(list(self.output.iterdir()), [self.target] if with_existing else [])

    def test_usage_refuses_unknown_option_and_shows_two_steps(self):
        response = self.run_cli(self.skill, self.output, "--unknown")
        self.assertEqual(response.returncode, 1, response.stdout + response.stderr)
        self.assertIn("Usage:", response.stdout)
        # tilde-ok: the text of the help example, not a path that is opened
        self.assertIn("~/Personal/.my-skill-work/my-skill/", response.stdout)
        self.assertIn("--confirm", response.stdout)
        self.assertFalse(self.output.exists())
        self.assertIn("--confirm", self.module.__doc__)
        # tilde-ok: the text of the help example, not a path that is opened
        self.assertIn("~/Personal/.my-skill-work/my-skill/", self.module.__doc__)


if __name__ == "__main__":
    unittest.main()

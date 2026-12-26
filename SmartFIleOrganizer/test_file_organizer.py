"""Automated tests for Project 2 (Smart File Organizer).

How to run (from the folder that contains file_organizer.py):
    python -m unittest -v test_file_organizer

Every test builds its own throw-away folder, runs the real program on it the way
a user would (as a command), then checks the output, the exit code and the files.
Nothing outside a temporary folder is ever touched.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from categories import CATEGORIES, get_category

APP_DIR = Path(__file__).resolve().parent
SCRIPT = APP_DIR / "file_organizer.py"

# The practice folder from the manual test plan: file name -> folder it must end up in.
EXPECTED_PLACEMENT = {
    "photo1.jpg": "Images",
    "PHOTO2.JPG": "Images",
    "notes.txt": "Documents",
    "report.pdf": "Documents",
    "my file (1).pdf": "Documents",
    "résumé.docx": "Documents",
    "budget.xlsx": "Spreadsheets",
    "slides.pptx": "Presentations",
    "song.mp3": "Audio",
    "movie.mkv": "Videos",
    "archive.tar.gz": "Archives",
    "setup.exe": "Installers",
    "script.py": "Code",
    "README": "Others",
    "unknown.xyz": "Others",
}

# Permission tests need a normal (non-admin) user on Linux/macOS.
CANNOT_TEST_PERMISSIONS = os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0)


class OrganizerTestCase(unittest.TestCase):
    """Gives every test a fresh, empty 'messy' folder and a way to run the program."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)          # deleted automatically after the test
        self.root = Path(tmp.name)
        self.folder = self.root / "messy"
        self.folder.mkdir()

    # ----- helpers -----
    def make(self, *names, text=""):
        """Create files (and any parent folders) inside the messy folder."""
        for name in names:
            path = self.folder / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

    def make_standard(self):
        """15 movable files + 1 hidden file + 1 sub-folder (17 entries in total)."""
        self.make(*EXPECTED_PLACEMENT)
        self.make(".hidden", "old_stuff/inner.txt")

    def run_cli(self, *args, cwd=None, env=None):
        """Run file_organizer.py like a user would and return the finished process."""
        full_env = {**os.environ, "PYTHONIOENCODING": "utf-8", **(env or {})}
        return subprocess.run(
            [sys.executable, str(SCRIPT), *map(str, args)],
            capture_output=True, text=True, encoding="utf-8", cwd=cwd, env=full_env,
        )

    @staticmethod
    def output(result):
        """Everything the program printed (log lines go to stderr, the summary to stdout).

        Windows prints paths with backslashes, so they are turned into "/" to let
        the same tests work on every operating system.
        """
        return (result.stdout + result.stderr).replace(os.sep, "/")

    def files(self):
        """Every file under the messy folder, as 'Folder/name' strings."""
        return {p.relative_to(self.folder).as_posix()
                for p in self.folder.rglob("*") if p.is_file()}

    def folders(self):
        """Every sub-folder under the messy folder."""
        return {p.relative_to(self.folder).as_posix()
                for p in self.folder.rglob("*") if p.is_dir()}


# =====================================================================
# 1. categories.py (pure function tests, no folders needed)
# =====================================================================
class TestCategories(unittest.TestCase):
    def test_every_listed_extension_maps_to_its_category(self):
        for category, extensions in CATEGORIES.items():
            for ext in extensions:
                with self.subTest(extension=ext):
                    self.assertEqual(get_category(Path(f"file{ext}")), category)

    def test_no_extension_is_listed_in_two_categories(self):
        everything = [ext for exts in CATEGORIES.values() for ext in exts]
        # set() throws duplicates away, so equal lengths means there were none
        self.assertEqual(len(everything), len(set(everything)))

    def test_matching_ignores_upper_and_lower_case(self):
        self.assertEqual(get_category(Path("PHOTO.JPG")), "Images")
        self.assertEqual(get_category(Path("Photo.JpG")), "Images")

    def test_file_without_extension_goes_to_others(self):
        self.assertEqual(get_category(Path("README")), "Others")

    def test_unknown_extension_goes_to_others(self):
        self.assertEqual(get_category(Path("data.xyz")), "Others")

    def test_only_the_last_extension_counts(self):
        self.assertEqual(get_category(Path("archive.tar.gz")), "Archives")
        self.assertEqual(get_category(Path("photo.jpg.txt")), "Documents")


# =====================================================================
# 2. --dry-run
# =====================================================================
class TestDryRun(OrganizerTestCase):
    def test_nothing_is_moved_and_no_folders_are_created(self):
        self.make_standard()
        files_before, folders_before = self.files(), self.folders()
        result = self.run_cli(self.folder, "--dry-run")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(self.files(), files_before)
        self.assertEqual(self.folders(), folders_before)

    def test_summary_uses_would_be_moved_wording(self):
        self.make_standard()
        out = self.output(self.run_cli(self.folder, "--dry-run"))
        self.assertIn("(dry run)", out)
        self.assertEqual(out.count("[DRY RUN]"), 15)
        self.assertIn("15 file(s) would be moved, 0 failed", out)

    def test_preview_matches_what_a_real_run_does(self):
        self.make_standard()
        self.make("Documents/report.pdf", "report (1).pdf")     # forces renames
        preview = re.findall(r"\[DRY RUN\] (.+) -> (.+)", self.output(self.run_cli(self.folder, "--dry-run")))
        actual = re.findall(r"Moved (.+) -> (.+)", self.output(self.run_cli(self.folder)))
        self.assertEqual(len(preview), 16)
        self.assertEqual(preview, actual)

    def test_preview_never_promises_one_name_to_two_files(self):
        self.make("Documents/report.pdf", "report.pdf", "report (1).pdf")
        preview = re.findall(r"\[DRY RUN\] .+ -> (.+)", self.output(self.run_cli(self.folder, "--dry-run")))
        self.assertEqual(len(preview), 2)
        self.assertEqual(len(set(preview)), 2, f"two files share one destination: {preview}")


# =====================================================================
# 3. Real runs
# =====================================================================
class TestRealRun(OrganizerTestCase):
    def test_each_file_lands_in_the_right_folder(self):
        self.make_standard()
        result = self.run_cli(self.folder)
        self.assertEqual(result.returncode, 0)
        for name, category in EXPECTED_PLACEMENT.items():
            with self.subTest(file=name):
                self.assertTrue((self.folder / category / name).is_file())
                self.assertFalse((self.folder / name).exists())

    def test_hidden_files_and_subfolders_are_left_alone(self):
        self.make_standard()
        self.run_cli(self.folder)
        self.assertTrue((self.folder / ".hidden").is_file())
        self.assertTrue((self.folder / "old_stuff" / "inner.txt").is_file())

    def test_summary_counts_are_correct(self):
        self.make_standard()
        out = self.output(self.run_cli(self.folder))
        for category, count in {"Documents": 4, "Images": 2, "Others": 2, "Audio": 1}.items():
            with self.subTest(category=category):
                self.assertRegex(out, rf"(?m)^{category}\s+{count}$")
        self.assertIn("15 file(s) moved, 0 failed", out)

    def test_file_contents_survive_the_move(self):
        self.make("notes.txt", text="my important notes")
        self.run_cli(self.folder)
        self.assertEqual((self.folder / "Documents" / "notes.txt").read_text(encoding="utf-8"),
                         "my important notes")

    def test_existing_category_folder_is_reused(self):
        self.make("Documents/old.pdf", "new.pdf")
        result = self.run_cli(self.folder)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(self.files(), {"Documents/old.pdf", "Documents/new.pdf"})

    def test_running_twice_does_nothing_the_second_time(self):
        self.make_standard()
        self.run_cli(self.folder)
        after_first = self.files()
        second = self.run_cli(self.folder)
        self.assertEqual(second.returncode, 0)
        self.assertIn("Nothing to organize.", self.output(second))
        self.assertEqual(self.files(), after_first)

    def test_empty_folder(self):
        result = self.run_cli(self.folder)
        self.assertEqual(result.returncode, 0)
        self.assertIn("Nothing to organize.", self.output(result))

    def test_folder_that_contains_only_subfolders(self):
        (self.folder / "a_folder").mkdir()
        result = self.run_cli(self.folder)
        self.assertEqual(result.returncode, 0)
        self.assertIn("Nothing to organize.", self.output(result))


# =====================================================================
# 4. Name collisions
# =====================================================================
class TestCollisions(OrganizerTestCase):
    def test_existing_file_is_never_overwritten(self):
        self.make("Documents/report.pdf", text="OLD")
        self.make("report.pdf", text="NEW")
        self.run_cli(self.folder)
        self.assertEqual((self.folder / "Documents" / "report.pdf").read_text(), "OLD")
        self.assertEqual((self.folder / "Documents" / "report (1).pdf").read_text(), "NEW")

    def test_repeated_collisions_get_increasing_numbers(self):
        self.make("report.pdf")
        self.run_cli(self.folder)
        for number in (1, 2, 3):
            with self.subTest(round=number):
                self.make("report.pdf")
                self.run_cli(self.folder)
                self.assertTrue((self.folder / "Documents" / f"report ({number}).pdf").is_file())

    def test_two_files_competing_for_the_same_free_name(self):
        self.make("Documents/report.pdf", "report.pdf", "report (1).pdf")
        self.run_cli(self.folder)
        self.assertEqual(self.files(), {"Documents/report.pdf",
                                        "Documents/report (1).pdf",
                                        "Documents/report (2).pdf"})

    def test_file_without_extension_collides_correctly(self):
        self.make("Others/README", "README")
        self.run_cli(self.folder)
        self.assertEqual(self.files(), {"Others/README", "Others/README (1)"})

    def test_double_extension_is_kept_when_renaming(self):
        self.make("Archives/data.tar.gz", "data.tar.gz")
        self.run_cli(self.folder)
        self.assertTrue((self.folder / "Archives" / "data (1).tar.gz").is_file())


# =====================================================================
# 5. Logging
# =====================================================================
class TestLogging(OrganizerTestCase):
    def test_normal_run_hides_debug_messages(self):
        self.make_standard()
        self.assertNotIn("[DEBUG]", self.output(self.run_cli(self.folder)))

    def test_verbose_run_shows_debug_messages(self):
        self.make_standard()
        out = self.output(self.run_cli(self.folder, "-v", "--dry-run"))
        self.assertIn("[DEBUG] Found 17 entries, 15 are movable files", out)

    def test_log_lines_start_with_time_and_level(self):
        self.make("a.txt")
        out = self.output(self.run_cli(self.folder, "--dry-run"))
        self.assertRegex(out, r"(?m)^\d\d:\d\d:\d\d \[INFO\] Organizing ")

    def test_log_file_receives_the_messages(self):
        self.make("photo1.jpg")
        log = self.root / "run.log"
        self.run_cli(self.folder, "--log-file", log)
        logged = log.read_text(encoding="utf-8").replace(os.sep, "/")
        self.assertIn("Moved photo1.jpg -> Images/photo1.jpg", logged)

    def test_log_file_is_appended_to_not_overwritten(self):
        self.make("a.txt")
        log = self.root / "run.log"
        self.run_cli(self.folder, "--dry-run", "--log-file", log)
        self.run_cli(self.folder, "--dry-run", "--log-file", log)
        self.assertEqual(log.read_text(encoding="utf-8").count("Organizing"), 2)

    def test_log_file_inside_the_target_folder_is_not_moved(self):
        self.make("a.txt")
        log = self.folder / "run.log"
        result = self.run_cli(self.folder, "--log-file", log)
        self.assertEqual(result.returncode, 0)
        self.assertTrue(log.is_file())
        self.assertNotIn("Others", self.folders())

    def test_log_file_in_a_missing_folder_gives_a_clean_error(self):
        self.make("a.txt")
        result = self.run_cli(self.folder, "--log-file", self.root / "no_such_dir" / "x.log")
        out = self.output(result)
        self.assertEqual(result.returncode, 1)
        self.assertIn("cannot open log file", out)
        self.assertNotIn("Traceback", out)
        self.assertEqual(self.files(), {"a.txt"})        # and nothing was moved

    def test_log_file_path_that_is_a_folder_gives_a_clean_error(self):
        self.make("a.txt")
        result = self.run_cli(self.folder, "--log-file", self.folder)
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("Traceback", self.output(result))


# =====================================================================
# 6. Command-line arguments and paths
# =====================================================================
class TestArguments(OrganizerTestCase):
    def test_missing_folder_argument_is_a_usage_error(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 2)
        self.assertIn("required: folder", self.output(result))

    def test_unknown_option_is_a_usage_error(self):
        self.assertEqual(self.run_cli(self.folder, "--foo").returncode, 2)

    def test_two_folders_is_a_usage_error(self):
        self.assertEqual(self.run_cli(self.folder, self.root).returncode, 2)

    def test_help_works(self):
        result = self.run_cli("--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("--dry-run", result.stdout)

    def test_nonexistent_folder(self):
        result = self.run_cli(self.root / "does_not_exist")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Not a folder", self.output(result))

    def test_path_that_is_a_file(self):
        self.make("a.txt")
        result = self.run_cli(self.folder / "a.txt")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Not a folder", self.output(result))

    def test_dot_works_when_run_from_inside_the_target(self):
        self.make("a.txt")
        result = self.run_cli(".", cwd=self.folder)
        self.assertEqual(result.returncode, 0)
        self.assertIn("Documents/a.txt", self.files())

    def test_trailing_slash_is_fine(self):
        self.make("a.txt")
        result = self.run_cli(str(self.folder) + os.sep)
        self.assertEqual(result.returncode, 0)
        self.assertIn("Documents/a.txt", self.files())

    def test_folder_name_with_spaces(self):
        spaced = self.root / "my messy folder"
        spaced.mkdir()
        (spaced / "a.png").touch()
        result = self.run_cli(spaced)
        self.assertEqual(result.returncode, 0)
        self.assertTrue((spaced / "Images" / "a.png").is_file())

    def test_tilde_is_expanded(self):
        downloads = self.root / "Downloads"
        downloads.mkdir()
        (downloads / "a.png").touch()
        fake_home = {"HOME": str(self.root), "USERPROFILE": str(self.root)}
        result = self.run_cli("~/Downloads", env=fake_home)
        self.assertEqual(result.returncode, 0)
        self.assertTrue((downloads / "Images" / "a.png").is_file())


# =====================================================================
# 7. Safety guards
# =====================================================================
class TestSafety(OrganizerTestCase):
    def test_refuses_to_organize_the_scripts_own_folder(self):
        result = self.run_cli(APP_DIR, "--dry-run")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Refusing to organize the folder that contains this script", self.output(result))

    def test_refuses_even_when_the_path_is_written_differently(self):
        sneaky = APP_DIR / ".." / APP_DIR.name / "."
        result = self.run_cli(sneaky, "--dry-run")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Refusing", self.output(result))

    def test_a_subfolder_of_the_script_folder_is_allowed(self):
        sub = Path(tempfile.mkdtemp(dir=APP_DIR))
        self.addCleanup(shutil.rmtree, sub, True)
        (sub / "x.png").touch()
        result = self.run_cli(sub, "--dry-run")
        self.assertEqual(result.returncode, 0)
        self.assertIn("Images/x.png", self.output(result))


# =====================================================================
# 8. Failures must not stop the rest of the work
# =====================================================================
class TestFailures(OrganizerTestCase):
    def test_a_file_named_like_a_category_folder_fails_alone(self):
        # 'Others' has no extension, so it belongs in a folder called 'Others', which
        # cannot be created because a *file* with that name already exists.
        self.make("Others", "a.pdf")
        result = self.run_cli(self.folder)
        out = self.output(result)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Could not move Others", out)
        self.assertIn("1 file(s) moved, 1 failed", out)
        self.assertTrue((self.folder / "Documents" / "a.pdf").is_file())
        self.assertTrue((self.folder / "Others").is_file())

    @unittest.skipIf(CANNOT_TEST_PERMISSIONS, "needs a normal (non-admin) Linux/macOS user")
    def test_read_only_category_folder_fails_only_that_file(self):
        docs = self.folder / "Documents"
        docs.mkdir()
        self.make("a.pdf", "b.jpg")
        os.chmod(docs, 0o555)
        self.addCleanup(os.chmod, docs, 0o755)
        result = self.run_cli(self.folder)
        out = self.output(result)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Could not move a.pdf", out)
        self.assertTrue((self.folder / "a.pdf").is_file())
        self.assertTrue((self.folder / "Images" / "b.jpg").is_file())

    @unittest.skipIf(CANNOT_TEST_PERMISSIONS, "needs a normal (non-admin) Linux/macOS user")
    def test_read_only_target_folder_is_refused(self):
        self.make("a.txt")
        os.chmod(self.folder, 0o555)
        self.addCleanup(os.chmod, self.folder, 0o755)
        result = self.run_cli(self.folder)
        self.assertEqual(result.returncode, 1)
        self.assertIn("No write permission", self.output(result))
        self.assertTrue((self.folder / "a.txt").is_file())


# =====================================================================
# 9. Odd names, symlinks, volume
# =====================================================================
class TestUnusualFiles(OrganizerTestCase):
    def test_odd_names_are_sorted_correctly(self):
        cases = {
            "weird #1 & 100%.pdf": "Documents",
            "UPPER.MP4": "Videos",
            "a.b.c.d.mp3": "Audio",
            "dots...txt": "Documents",
            "noext": "Others",
        }
        self.make(*cases)
        self.run_cli(self.folder)
        for name, category in cases.items():
            with self.subTest(file=name):
                self.assertTrue((self.folder / category / name).is_file())

    @unittest.skipIf(os.name == "nt", "symlinks need special rights on Windows")
    def test_symlinks(self):
        self.make("real.txt")
        os.symlink("real.txt", self.folder / "link.txt")          # link to a file
        os.symlink("missing.txt", self.folder / "broken.txt")     # link to nothing
        (self.folder / "adir").mkdir()
        os.symlink("adir", self.folder / "dirlink")               # link to a folder
        result = self.run_cli(self.folder)
        self.assertEqual(result.returncode, 0)
        self.assertTrue((self.folder / "Documents" / "real.txt").is_file())
        self.assertTrue((self.folder / "Documents" / "link.txt").is_symlink())
        self.assertTrue((self.folder / "broken.txt").is_symlink())      # skipped
        self.assertTrue((self.folder / "dirlink").is_symlink())         # skipped

    def test_six_hundred_files(self):
        extensions = [".jpg", ".pdf", ".mp3", ".py", ".zip", ".xyz"]
        self.make(*(f"file{i}{extensions[i % 6]}" for i in range(600)))
        result = self.run_cli(self.folder)
        self.assertEqual(result.returncode, 0)
        self.assertIn("600 file(s) moved, 0 failed", self.output(result))
        for category in ("Images", "Documents", "Audio", "Code", "Archives", "Others"):
            with self.subTest(category=category):
                self.assertEqual(len(list((self.folder / category).iterdir())), 100)


class TestSkipping(OrganizerTestCase):
    def test_unfinished_downloads_are_left_alone(self):
        self.make("movie.mp4.crdownload", "setup.exe.part")
        self.run_cli(self.folder)
        self.assertEqual(self.files(), {"movie.mp4.crdownload", "setup.exe.part"})

    def test_windows_system_files_shortcuts_and_logs_are_left_alone(self):
        self.make("desktop.ini", "Thumbs.DB", "shortcut.lnk", "old.log")
        self.run_cli(self.folder)
        self.assertEqual(
            self.files(),
            {"desktop.ini", "Thumbs.DB", "shortcut.lnk", "old.log"},
        )


class TestCategoryBlock(OrganizerTestCase):
    def test_dry_run_warns_when_category_folder_is_a_file(self):
        self.make("Images", "photo.jpg")
        result = self.run_cli(self.folder, "--dry-run")
        out = self.output(result)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Could not move photo.jpg", out)
        self.assertTrue((self.folder / "photo.jpg").is_file())


if __name__ == "__main__":
    unittest.main(verbosity=2)

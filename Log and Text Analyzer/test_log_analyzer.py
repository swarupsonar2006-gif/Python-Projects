"""Tests for Project 3. Run from this folder:  python -m unittest -v test_log_analyzer"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from log_analyzer import analyze_log, normalize, parse_lines, read_lines

SCRIPT = Path(__file__).resolve().parent / "log_analyzer.py"


def line(time="09:00:00", level="INFO", module="auth", message="ok", date="2026-12-20"):
    """Build one well-formed log line."""
    return f"{date} {time} {level} {module} {message}"


SAMPLE = [
    line("09:05:00", message="Login success user=asha ip=192.168.1.10"),
    line("09:15:00", "WARNING", message="Login failed user=ravi ip=10.0.0.7"),
    line("09:16:00", "ERROR", message="Account locked user=ravi ip=10.0.0.7"),
    line("10:04:00", "ERROR", "database", "Timeout after 30 seconds"),
    line("10:05:00", "ERROR", "database", "Timeout after 45 seconds"),
    "this line is broken",
    line("11:00:00", "CRITICAL", "database", "Database is down"),
]


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def write(self, lines, name="test.log", encoding="utf-8"):
        path = self.folder / name
        path.write_text("".join(f"{x}\n" for x in lines), encoding=encoding)
        return path

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *map(str, args)],
            capture_output=True, text=True, encoding="utf-8",
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        )

    def report(self, lines, *options):
        result = self.run_cli(self.write(lines), *options)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout


class TestParsing(Base):
    def test_good_line_is_split_into_fields(self):
        [(number, record)] = list(parse_lines([line(message="hello world")]))
        self.assertEqual(number, 1)
        self.assertEqual(record["level"], "INFO")
        self.assertEqual(record["module"], "auth")
        self.assertEqual(record["message"], "hello world")

    def test_blank_lines_are_skipped_but_still_numbered(self):
        numbers = [n for n, _ in parse_lines(["", line(), "   ", line()])]
        self.assertEqual(numbers, [2, 4])

    def test_bad_lines_give_none(self):
        for bad in ["garbage", line(level="info"), line(level="NOTICE"), "  " + line()]:
            with self.subTest(bad=bad):
                self.assertIsNone(list(parse_lines([bad]))[0][1])

    def test_normalize_hides_changing_parts(self):
        self.assertEqual(normalize("user=ravi ip=10.0.0.7 tried 3 times"),
                         "user=<name> ip=<ip> tried <n> times")

    def test_analyze_collects_users_and_ips(self):
        stats = analyze_log(parse_lines(SAMPLE))
        self.assertEqual(stats["users"], {"asha", "ravi"})
        self.assertEqual(stats["ips"]["10.0.0.7"], 2)
        self.assertEqual(stats["bad_lines"], [6])

    def test_read_lines_is_a_generator(self):
        lines = read_lines(self.write(["a", "b"]))
        self.assertEqual(next(lines), "a")
        self.assertEqual(list(lines), ["b"])


class TestReport(Base):
    def test_total_and_level_counts(self):
        out = self.report(SAMPLE)
        self.assertIn("Entries analyzed: 6", out)
        for level, count in [("INFO", 1), ("WARNING", 1), ("ERROR", 3), ("CRITICAL", 1)]:
            with self.subTest(level=level):
                self.assertRegex(out, rf"(?m)^  {level}\s+{count}$")

    def test_entries_per_hour_even_when_out_of_order(self):
        out = self.report([line("11:00:00"), line("09:00:00"), line("11:30:00")])
        self.assertIn("2026-12-20 09:00  #\n", out)
        self.assertIn("2026-12-20 11:00  ##\n", out)
        self.assertLess(out.index("09:00"), out.index("11:00"))

    def test_similar_errors_are_counted_together(self):
        self.assertIn("2 x Timeout after <n> seconds", self.report(SAMPLE))

    def test_modules_are_ordered_by_error_count(self):
        out = self.report(SAMPLE)
        self.assertLess(out.index("database (3)"), out.index("auth (1)"))

    def test_at_most_two_examples_per_module(self):
        out = self.report([line(level="ERROR", message=f"fail {i}") for i in range(5)])
        self.assertEqual(out.count("      - "), 2)

    def test_unreadable_line_numbers(self):
        self.assertIn("Unreadable lines: 6", self.report(SAMPLE))

    def test_level_filter_ignores_case(self):
        out = self.report(SAMPLE, "--level", "error")
        self.assertIn("Entries analyzed: 3", out)
        self.assertNotIn("WARNING", out)

    def test_top_limits_results(self):
        out = self.report(SAMPLE, "--top", "1")
        self.assertNotIn("Database is down", out.split("Errors by module")[0])
        self.assertNotIn("192.168.1.10", out)

    def test_windows_editor_marker_is_ignored(self):
        path = self.write([line()], encoding="utf-8-sig")
        self.assertNotIn("Unreadable", self.run_cli(path).stdout)

    def test_large_file(self):
        self.assertIn("Entries analyzed: 20000", self.report([line()] * 20000))

    def test_empty_file_says_no_entries(self):
        self.assertIn("No entries found.", self.report([]))

    def test_only_bad_lines_reports_no_entries_and_line_numbers(self):
        out = self.report(["broken", "still broken"])
        self.assertIn("No entries found.", out)
        self.assertIn("Unreadable lines: 1, 2", out)


class TestTextMode(Base):
    def test_counts(self):
        out = self.report(["The cat sat on the mat.", "A CAT and a dog!"], "--text")
        self.assertIn("Lines: 2", out)
        self.assertIn("Words (without stopwords): 5", out)
        self.assertIn("Different words: 4", out)
        self.assertRegex(out, r"(?m)^  cat\s+2$")

    def test_apostrophes_stay_inside_words(self):
        self.assertIn("don't", self.report(["don't stop"], "--text"))

    def test_accented_words_stay_whole(self):
        self.assertIn("résumé", self.report(["résumé"], "--text"))

    def test_devanagari_words_are_counted_and_english_stopwords_still_work(self):
        out = self.report(["यह है मराठी भाषा"], "--text")
        self.assertIn("Words (without stopwords): 4", out)
        self.assertRegex(out, r"(?m)^  है\s+1$")

    def test_apostrophes_only_join_letters_inside_a_word(self):
        out = self.report(["'quoted' don't"], "--text")
        self.assertIn("quoted", out)
        self.assertIn("don't", out)
        self.assertNotRegex(out, r"(?m)^  'quoted'")


class TestErrors(Base):
    def check(self, code, message, *args):
        result = self.run_cli(*args)
        self.assertEqual(result.returncode, code)
        self.assertIn(message, result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_missing_file(self):
        self.check(1, "cannot read file", self.folder / "none.log")

    def test_folder_instead_of_file(self):
        self.check(1, "cannot read file", self.folder)

    def test_top_below_one(self):
        for value in ("0", "-3"):
            with self.subTest(top=value):
                self.check(1, "at least 1", self.write([line()]), "--top", value)

    def test_usage_errors(self):
        path = self.write([line()])
        self.check(2, "invalid choice", path, "--level", "LOUD")
        self.check(2, "invalid int value", path, "--top", "abc")
        self.check(2, "required: file")

    def test_level_cannot_be_used_with_text_mode(self):
        self.check(2, "--level cannot be used with --text",
                   self.write([line()]), "--text", "--level", "ERROR")


if __name__ == "__main__":
    unittest.main(verbosity=2)

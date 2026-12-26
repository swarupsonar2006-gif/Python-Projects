# Log and Text Analyzer

A Python command-line tool for summarizing structured application logs or
counting words in plain-text files. The project uses only Python's standard
library.

## Requirements

- Python 3
- No third-party packages

## Project files

- `log_analyzer.py` — command-line application and analysis logic
- `test_log_analyzer.py` — automated tests
- `sample.log` — example structured log input
- `story.txt` — example plain-text input

## Quick start

Open PowerShell or a terminal in the project folder:

```powershell
cd "C:\Python Projects\Log and Text Analyzer"
```

Analyze the included log:

```powershell
python .\log_analyzer.py .\sample.log
```

Analyze the included text file in word-count mode:

```powershell
python .\log_analyzer.py .\story.txt --text
```

## Analyze a log file

The expected log-line format is:

```text
YYYY-MM-DD HH:MM:SS LEVEL module message
```

Supported levels are `DEBUG`, `INFO`, `WARNING`, `ERROR`, and `CRITICAL`.
For example:

```text
2026-12-20 09:16:00 ERROR database Connection timed out after 30 seconds
```

The report includes:

- Number of valid entries per log level
- Entry counts grouped by hour
- Most frequent normalized error messages
- Error counts by module, with up to two example messages for each module
- Most frequent IP addresses and usernames found in messages
- Line numbers for malformed non-empty log lines

Filter the report to one level with `--level` (case-insensitive):

```powershell
python .\log_analyzer.py .\sample.log --level error
```

Use `--top` to set the maximum number of results in ranked lists. It defaults
to `5` and must be at least `1`:

```powershell
python .\log_analyzer.py .\sample.log --top 3
python .\log_analyzer.py .\sample.log --level WARNING --top 10
```

Similar error messages are grouped by replacing changing values such as
usernames, IP addresses, and numbers with placeholders. This helps group errors
that differ only in those values.

## Analyze plain text

Pass `--text` to count words instead of parsing structured log entries:

```powershell
python .\log_analyzer.py .\story.txt --text
python .\log_analyzer.py .\story.txt --text --top 10
```

Text mode prints the number of input lines, total words after removing the
built-in English stopword list, the number of distinct remaining words, and the
most frequent words. Word matching supports accented letters, Devanagari text,
and apostrophes inside words (for example, `don't`). The stopword list is
English-only. `--level` is not valid with `--text`.

## Command-line options

```text
python log_analyzer.py FILE [--level {DEBUG,INFO,WARNING,ERROR,CRITICAL}]
                            [--top N] [--text]
```

- `FILE` — input file to read (required).
- `--level LEVEL` — include only log entries at the selected level; not allowed
  with `--text`.
- `--top N` — number of items shown in ranked lists; defaults to `5`.
- `--text` — treat the input as plain text rather than a structured log.

Input is read as UTF-8, with a UTF-8 byte-order mark accepted. Invalid byte
sequences are replaced during decoding. The reader processes the file
incrementally rather than loading it all into memory.

## Errors and exit codes

- Exit code `0`: analysis completed. A log with no valid entries reports
  `No entries found.`; malformed lines are still listed when present.
- Exit code `1`: input cannot be read, or `--top` is less than `1`.
- Exit code `2`: invalid command-line arguments, including an unsupported log
  level or using `--level` with `--text`.

Malformed log lines are reported as unreadable, not treated as a fatal file
error.

## Run the tests

From the project folder:

```powershell
python -m unittest -v test_log_analyzer
```

The tests cover parsing, summaries, filtering, text counts and Unicode words,
invalid arguments, read errors, and a 20,000-line input case. They use temporary
files and invoke the command-line application for end-to-end checks.

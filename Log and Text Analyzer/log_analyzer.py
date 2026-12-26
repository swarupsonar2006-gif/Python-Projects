"""Project 3: Log and Text Analyzer

Usage examples:
    python log_analyzer.py sample.log
    python log_analyzer.py sample.log --level ERROR
    python log_analyzer.py sample.log --top 3
    python log_analyzer.py story.txt --text
"""
import argparse
import re
import sys
from collections import Counter, defaultdict
from itertools import groupby, islice
from pathlib import Path

LOG_PATTERN = re.compile(
    r"^(?P<date>\d{4}-\d{2}-\d{2}) "
    r"(?P<time>\d{2}:\d{2}:\d{2}) "
    r"(?P<level>DEBUG|INFO|WARNING|ERROR|CRITICAL) "
    r"(?P<module>\w+) "
    r"(?P<message>.*)$"
)
IP_PATTERN = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
USER_PATTERN = re.compile(r"\buser=(\w+)")
LETTER = r"(?:[^\W\d_]|[\u0900-\u0963])"
WORD_PATTERN = re.compile(rf"{LETTER}+(?:'{LETTER}+)*")

LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")   # tuple: fixed order
ERROR_LEVELS = {"ERROR", "CRITICAL"}                          # set: fast "in" checks
STOPWORDS = {"a", "an", "and", "the", "to", "of", "in", "on", "is", "was", "it", "for", "with"}


def read_lines(path):
    """Generator: hand out one line at a time, so huge files fit in memory."""
    with open(path, "r", encoding="utf-8-sig", errors="replace") as f:
        for line in f:
            yield line.rstrip("\n")


def parse_lines(lines):
    """Generator: yield (line_number, record). record is None for a badly formed line."""
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        match = LOG_PATTERN.match(line)
        yield number, match.groupdict() if match else None


def normalize(message):
    """Hide the parts that change, so similar messages count as the same one."""
    message = IP_PATTERN.sub("<ip>", message)
    message = USER_PATTERN.sub("user=<name>", message)
    return re.sub(r"\d+", "<n>", message)


def analyze_log(records, level=None):
    """Read the records once and collect every statistic."""
    stats = {
        "levels": Counter(),
        "ips": Counter(),
        "errors": Counter(),
        "by_module": defaultdict(list),
        "users": set(),
        "hours": [],
        "bad_lines": [],
    }
    for number, record in records:
        if record is None:
            stats["bad_lines"].append(number)
            continue
        if level and record["level"] != level:
            continue

        message = record["message"]
        stats["levels"][record["level"]] += 1
        stats["ips"].update(IP_PATTERN.findall(message))
        stats["users"].update(USER_PATTERN.findall(message))
        stats["hours"].append(f"{record['date']} {record['time'][:2]}:00")

        if record["level"] in ERROR_LEVELS:
            stats["errors"][normalize(message)] += 1
            stats["by_module"][record["module"]].append(message)
    return stats


def print_report(stats, top):
    total = sum(stats["levels"].values())
    if total == 0:
        print("No entries found.")
        if stats["bad_lines"]:
            print(f"Unreadable lines: {', '.join(map(str, stats['bad_lines']))}")
        return

    print(f"Entries analyzed: {total}")

    print("\nBy level")
    for name in LEVELS:
        if stats["levels"][name]:
            print(f"  {name:<10}{stats['levels'][name]:>4}")

    print("\nEntries per hour")
    for hour, group in groupby(sorted(stats["hours"])):
        print(f"  {hour}  {'#' * sum(1 for _ in group)}")

    print(f"\nTop {top} error messages")
    for message, count in stats["errors"].most_common(top):
        print(f"  {count} x {message}")

    print("\nErrors by module")
    by_count = sorted(stats["by_module"].items(), key=lambda item: (-len(item[1]), item[0]))
    for module, messages in by_count:
        print(f"  {module} ({len(messages)})")
        for message in islice(messages, 2):          # show at most 2 examples
            print(f"      - {message}")

    print(f"\nTop {top} IP addresses")
    for ip, count in stats["ips"].most_common(top):
        print(f"  {ip:<16}{count:>3}")

    print(f"\nUsers seen: {', '.join(sorted(stats['users'])) or 'none'}")
    if stats["bad_lines"]:
        print(f"Unreadable lines: {', '.join(map(str, stats['bad_lines']))}")


def analyze_text(lines, top):
    words = Counter()
    line_count = 0
    for line in lines:
        line_count += 1
        found = WORD_PATTERN.findall(line.lower())
        words.update(filter(lambda word: word not in STOPWORDS, found))

    print(f"Lines: {line_count}")
    print(f"Words (without stopwords): {sum(words.values())}")
    print(f"Different words: {len(words)}")
    print(f"\nTop {top} words")
    for word, count in words.most_common(top):
        print(f"  {word:<15}{count:>4}")


def build_parser():
    parser = argparse.ArgumentParser(description="Analyze a log file or a text file")
    parser.add_argument("file", type=Path, help="File to analyze")
    parser.add_argument("--level", type=str.upper, choices=LEVELS, help="Only this log level")
    parser.add_argument("--top", type=int, default=5, help="How many results to show")
    parser.add_argument("--text", action="store_true", help="Treat the file as plain text")
    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    if args.text and args.level:
        parser.error("--level cannot be used with --text")

    if args.top < 1:
        print("Error: --top must be at least 1.", file=sys.stderr)
        return 1
    try:
        if args.text:
            analyze_text(read_lines(args.file), args.top)
        else:
            print_report(analyze_log(parse_lines(read_lines(args.file)), args.level), args.top)
    except OSError as err:
        print(f"Error: cannot read file: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

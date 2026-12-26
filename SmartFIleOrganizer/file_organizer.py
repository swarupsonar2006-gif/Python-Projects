"""Project 2: Smart File Organizer

Moves the files directly inside a folder into sub-folders by type
(Images, Documents, Videos, ...). Use --dry-run to preview first.

Usage examples:
    python file_organizer.py ~/Downloads --dry-run
    python file_organizer.py ~/Downloads
    python file_organizer.py ./messy -v --log-file organizer.log
"""
import argparse
import logging
import os
import shutil
import sys
from pathlib import Path

from categories import get_category

logger = logging.getLogger(__name__)
SCRIPT_DIR = Path(__file__).resolve().parent
SKIP_NAMES = {"desktop.ini", "thumbs.db"}
SKIP_EXTENSIONS = {".lnk", ".crdownload", ".part", ".log"}
COMPOUND_EXTENSIONS = (".tar.gz", ".tar.bz2", ".tar.xz")


# ---------- Logging ----------
def setup_logging(verbose=False, log_file=None):
    """Send log messages to the console and, optionally, to a file."""
    handlers = [logging.StreamHandler()]
    if log_file:
        handlers.append(logging.FileHandler(log_file, encoding="utf-8"))

    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
        handlers=handlers,
    )


# ---------- Core logic ----------
def collect_files(folder):
    """Return the regular, non-hidden files directly inside `folder` (not sub-folders)."""
    entries = list(folder.iterdir())
    files = [
        e for e in entries
        if e.is_file()
        and not e.name.startswith(".")
        and e.name.lower() not in SKIP_NAMES
        and e.suffix.lower() not in SKIP_EXTENSIONS
    ]
    logger.debug("Found %d entries, %d are movable files", len(entries), len(files))
    return sorted(files)


def unique_destination(destination, reserved=()):
    """Return `destination`, or 'name (1).ext', 'name (2).ext', ... if it is already taken.

    "Taken" means: it exists on disk, or it was already promised to an earlier
    file in this run (`reserved`). The second part keeps --dry-run honest, because
    in a dry run nothing is moved, so nothing new appears on disk.
    """
    if not destination.exists() and destination not in reserved:
        return destination

    name = destination.name
    lowered_name = name.lower()
    compound_suffix = next(
        (suffix for suffix in COMPOUND_EXTENSIONS if lowered_name.endswith(suffix)),
        "",
    )
    if compound_suffix:
        stem = name[:-len(compound_suffix)]
        extension = compound_suffix
    else:
        path = destination
        stem = path.stem
        extension = path.suffix

    counter = 1
    while True:
        candidate = destination.with_name(f"{stem} ({counter}){extension}")
        if not candidate.exists() and candidate not in reserved:
            return candidate
        counter += 1


def organize(folder, dry_run=False, ignore=()):
    """Move every file into a category sub-folder.

    Returns (moved, failed): a {category: count} dict and the number of failures.
    """
    files = [f for f in collect_files(folder) if f.resolve() not in ignore]
    moved = {}
    failed = 0
    reserved = set()      # destinations already promised to earlier files in this run

    for file in files:
        category = get_category(file)
        target_dir = folder / category

        if target_dir.exists() and not target_dir.is_dir():
            logger.error(
                "Could not move %s: category folder is blocked by a file: %s",
                file.name,
                target_dir,
            )
            failed += 1
            continue

        destination = unique_destination(target_dir / file.name, reserved)
        reserved.add(destination)
        shown = destination.relative_to(folder)

        try:
            if dry_run:
                logger.info("[DRY RUN] %s -> %s", file.name, shown)
            else:
                target_dir.mkdir(exist_ok=True)
                shutil.move(file, destination)
                logger.info("Moved %s -> %s", file.name, shown)
        except OSError as err:
            logger.error("Could not move %s: %s", file.name, err)
            failed += 1
            continue

        moved[category] = moved.get(category, 0) + 1

    return moved, failed


def print_summary(moved, failed, dry_run):
    verb = "would be moved" if dry_run else "moved"
    print("-" * 32)
    for category, count in sorted(moved.items()):
        print(f"{category:<16}{count:>4}")
    print("-" * 32)
    print(f"{sum(moved.values())} file(s) {verb}, {failed} failed")


# ---------- Command-line interface ----------
def build_parser():
    parser = argparse.ArgumentParser(
        description="Sort the files in a folder into sub-folders by type."
    )
    parser.add_argument("folder", type=Path, help="Folder to organize")
    parser.add_argument("--dry-run", action="store_true",
                        help="Show what would happen without moving anything")
    parser.add_argument("-v", "--verbose", action="store_true", help="Show debug messages")
    parser.add_argument("--log-file", type=Path, help="Also write the log to this file")
    return parser


def main():
    args = build_parser().parse_args()
    try:
        setup_logging(args.verbose, args.log_file)
    except OSError as err:
        # Logging is not configured yet, so report this one with print().
        print(f"Error: cannot open log file: {err}", file=sys.stderr)
        return 1

    folder = args.folder.expanduser().resolve()
    if not folder.is_dir():
        logger.error("Not a folder: %s", folder)
        return 1
    if folder == SCRIPT_DIR:
        logger.error("Refusing to organize the folder that contains this script.")
        return 1
    if not os.access(folder, os.W_OK):
        logger.error("No write permission for: %s", folder)
        return 1

    # Never move our own log file while we are still writing to it.
    ignore = {args.log_file.expanduser().resolve()} if args.log_file else set()

    logger.info("Organizing %s%s", folder, " (dry run)" if args.dry_run else "")
    moved, failed = organize(folder, args.dry_run, ignore)

    if not moved and not failed:
        print("Nothing to organize.")
    else:
        print_summary(moved, failed, args.dry_run)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

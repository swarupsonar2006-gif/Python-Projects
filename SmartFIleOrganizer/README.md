# Smart File Organizer

Smart File Organizer is a small Python command-line utility that sorts files in a
chosen folder into subfolders based on their file extensions. It only processes
files directly inside the target folder; it does not recurse into existing
subfolders.

## Requirements

- Python 3
- No third-party packages

## Project files

- `file_organizer.py` — command-line interface and file-moving logic
- `categories.py` — file-extension-to-category mapping
- `test_file_organizer.py` — automated tests
- `testFIle.py` — creates a small `messy` sample folder for manual testing

## Run the organizer

Open PowerShell or a terminal in this project folder:

```powershell
cd "C:\Python Projects\SmartFIleOrganizer"
```

Preview how files in a folder would be sorted without moving them:

```powershell
python .\file_organizer.py "C:\path\to\folder" --dry-run
```

If the preview looks right, run it without `--dry-run` to move the files:

```powershell
python .\file_organizer.py "C:\path\to\folder"
```

For example, to organize the current user's Downloads folder:

```powershell
python .\file_organizer.py "$HOME\Downloads" --dry-run
python .\file_organizer.py "$HOME\Downloads"
```

The second command performs the actual moves. Check the dry-run output first,
especially when choosing a folder containing important files.

## Try the included sample

Create the `messy` sample folder with sample files:

```powershell
python .\testFIle.py
```

Preview and then organize it:

```powershell
python .\file_organizer.py .\messy --dry-run
python .\file_organizer.py .\messy
```

The sample script creates files in `messy`; the organizer creates category
subfolders there when it runs normally.

## Categories

The organizer uses the file's final extension, without regard to letter case.
Unrecognized extensions and files without an extension go to `Others`.

| Category | Examples |
| --- | --- |
| Images | `.jpg`, `.jpeg`, `.png`, `.gif`, `.bmp`, `.webp`, `.svg`, `.heic` |
| Documents | `.pdf`, `.doc`, `.docx`, `.txt`, `.rtf`, `.odt`, `.md` |
| Spreadsheets | `.xls`, `.xlsx`, `.csv`, `.ods` |
| Presentations | `.ppt`, `.pptx`, `.odp` |
| Videos | `.mp4`, `.mkv`, `.avi`, `.mov`, `.wmv`, `.flv` |
| Audio | `.mp3`, `.wav`, `.aac`, `.flac`, `.ogg`, `.m4a` |
| Archives | `.zip`, `.rar`, `.7z`, `.tar`, `.gz` |
| Code | `.py`, `.js`, `.html`, `.css`, `.java`, `.c`, `.cpp`, `.json`, `.sql` |
| Installers | `.exe`, `.msi`, `.apk`, `.dmg` |
| Others | Everything else, including extensionless files |

Category definitions are maintained in `categories.py`.

## Options

```text
python file_organizer.py FOLDER [--dry-run] [-v | --verbose] [--log-file PATH]
```

- `FOLDER` — folder whose direct files should be organized (required).
- `--dry-run` — print planned moves without creating category folders or moving
  files.
- `-v`, `--verbose` — include debug-level details in the console output.
- `--log-file PATH` — also append log messages to the specified log file. The
  current run's log file is excluded from organizing.

## Safety and file handling

- Hidden files (names beginning with `.`) are not moved.
- `desktop.ini` and `thumbs.db` are skipped, ignoring case.
- Files with `.lnk`, `.crdownload`, `.part`, or `.log` extensions are skipped,
  ignoring case. This leaves shortcuts and likely in-progress downloads alone.
- Existing subfolders are not traversed or moved.
- The program refuses to organize the folder containing its own script.
- If a category name is already occupied by a file, affected files are reported
  as failed; other files can still be processed. This is also reported during a
  dry run.
- A name collision never overwrites the existing destination. The incoming file
  gets a numbered name such as `report (1).pdf`. Supported compound archive
  suffixes such as `.tar.gz` are kept together when a collision is renamed.
- The command prints a count summary. It returns exit code `0` when all
  considered moves succeed (including a dry run), and `1` for folder or move
  errors. Invalid command-line usage is reported by `argparse`.

## Run the tests

From the project folder:

```powershell
python -m unittest -v test_file_organizer
```

The automated tests use temporary folders and run the actual command-line
program. They cover categorization, dry runs, moves, name collisions, logging,
arguments, safety checks, and error handling.

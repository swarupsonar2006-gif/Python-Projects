# Expense Tracker

A small command-line expense tracker written in Python. Add expenses, review them in a table, filter by category or month, view category totals, and delete entries by ID.

## Requirements

- Python 3.7 or later
- No third-party packages

## Run

Open PowerShell or Command Prompt and run the app from this folder:

```powershell
cd "C:\Python Projects\ExpenseTracker"
python code.py --help
```

The help command lists the available subcommands and options.

## Commands

### Add an expense

```powershell
python code.py add 250 food -n "lunch with friends"
python code.py add 99.50 travel -d 2026-12-20 -n "bus fare"
```

Syntax:

```text
python code.py add AMOUNT CATEGORY [-n NOTE] [-d YYYY-MM-DD]
```

The amount must be a finite number greater than zero. Categories are trimmed and stored in lowercase. The date defaults to today and must be a valid `YYYY-MM-DD` date when supplied.

### List expenses

```powershell
python code.py list
python code.py list --category food
python code.py list --month 2026-12
python code.py list --category food --month 2026-12
```

The list displays matching expenses and their total.

### Show a summary

```powershell
python code.py summary
python code.py summary --month 2026-12
```

The summary groups matching expenses by category and shows each category's share of the total.

### Delete an expense

Use the ID shown by `list`:

```powershell
python code.py delete 3
```

## Data and backups

The app reads and writes `expenses.json` in the current working directory. Running it from this folder keeps the data file here. If the file contains invalid JSON or records with an unexpected structure, the app moves it to a timestamped `expenses.json.*.bak` file and starts with an empty list. Keep backup files if you may need to recover data.

## Errors

Invalid amounts, empty categories, invalid dates, and attempts to delete a missing ID print an error and exit with a non-zero status. This allows scripts to detect a failed command.

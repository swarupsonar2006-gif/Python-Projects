#starting the first project which is expense tracker which will help to track the expenses of the user and will also help to manage the budget of the user.
#this project will be built using python and will be a command line application which will help the user to track the expenses and will also help to manage the budget of the user.
#and it will cover the basics of Python programming.

"""Project 1: CLI Expense Tracker
Usage examples:
    python expense_tracker.py add 250 food -n "lunch with friends"
    python expense_tracker.py list
    python expense_tracker.py list --month 2026-12
    python expense_tracker.py summary
    python expense_tracker.py delete 3
"""

#Importing the necessary libraries for the project
import argparse
import json
import math
import sys
from datetime import datetime
from pathlib import Path

DATA_FILE = Path("expenses.json")
DATE_FORMAT = "%Y-%m-%d"
REQUIRED_KEYS = {"id", "amount", "category", "note", "date"}

#Storage layer : Reading and writing the file

def load_expenses():
    """Return the list of expenses from the disk ([] if nothing saved yet)."""
    if not DATA_FILE.exists():
        return []
    try:
        with open(DATA_FILE, "r") as f:
            expenses = json.load(f)
    except json.JSONDecodeError:
        expenses = None

    if not isinstance(expenses, list) or any(
        not isinstance(expense, dict) or not REQUIRED_KEYS <= expense.keys()
        for expense in expenses
    ):
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S%f")
        backup_file = DATA_FILE.with_name(f"{DATA_FILE.name}.{timestamp}.bak")
        suffix = 1
        while backup_file.exists():
            backup_file = DATA_FILE.with_name(f"{DATA_FILE.name}.{timestamp}.{suffix}.bak")
            suffix += 1
        DATA_FILE.replace(backup_file)
        print("Warning: data file is corrupted. Backed it up and started with an empty list.")
        return []
    return expenses


def save_expenses(expenses):
    """Write the full list of expenses to disk."""
    with open(DATA_FILE, "w") as f:
        json.dump(expenses, f, indent=2)


#Feature Functions

def add_expenses(amount, category, note="", date=None):
    if not math.isfinite(amount) or amount <= 0:
        raise ValueError("Amount must be a positive number.")

    category = category.strip()
    if not category:
        raise ValueError("Category cannot be empty.")

    if date is None:
        date = datetime.now().strftime(DATE_FORMAT)
    else:
        datetime.strptime(date, DATE_FORMAT)  # raises ValueError if the format is wrong

    expenses = load_expenses()
    next_id = max((e["id"] for e in expenses), default=0) + 1

    expense = {
        "id": next_id,
        "amount": amount,
        "category": category.lower(),
        "note": note,
        "date": date
    }
    expenses.append(expense)
    save_expenses(expenses)
    print(f"Added expense #{next_id}: Rs {amount:.2f} on {expense['category']}")


def filter_expenses(expenses, category=None, month=None):
    """Return only the expenses matching the given category and/or month (YYYY-MM)."""
    result = expenses
    if category:
        category = category.strip().lower()
        result = [e for e in result if e["category"] == category]
    if month:
        result = [e for e in result if e["date"].startswith(month)]
    return result


def list_expenses(category=None, month=None):
    rows = filter_expenses(load_expenses(), category, month)
    if not rows:
        print("No expenses found.")
        return

    print(f"{'ID':<5}{'Date':<12}{'Category':<12}{'Amount':>10}  Note")
    print("-" * 50)
    for e in rows:
        print(f"{e['id']:<5}{e['date']:<12}{e['category']:<12}{e['amount']:>10.2f}  {e['note']}")
    print("-" * 50)
    print(f"{'Total':<29}{sum(e['amount'] for e in rows):>10.2f}")


def show_summary(month=None):
    rows = filter_expenses(load_expenses(), month=month)
    if not rows:
        print("No expenses found.")
        return

    totals = {}
    for e in rows:
        totals[e["category"]] = totals.get(e["category"], 0) + e["amount"]

    grand_total = sum(totals.values())
    print(f"Summary{' for ' + month if month else ''}")
    print("-" * 36)
    for cat, total in sorted(totals.items(), key=lambda items:items[1], reverse=True):
        print(f"{cat:<14}{total:>10.2f} ({total / grand_total * 100:5.1f}%)")
    print("-" * 36)
    print(f"{'Total':<14}{grand_total:>10.2f}")


def delete_expense(expense_id):
    expenses = load_expenses()
    remaining = [e for e in expenses if e["id"] != expense_id]
    if len(remaining) == len(expenses):
        raise ValueError(f"No expense with id {expense_id}.")
    save_expenses(remaining)
    print(f"Deleted expense #{expense_id}.")


#Command line interface using argparse
def build_parser():
    parser = argparse.ArgumentParser(description="Simple CLI Expense Tracker")
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="Add a new expense")
    p_add.add_argument("amount", type=float, help="Amount spent")
    p_add.add_argument("category", help="eg. food, transport, entertainment")
    p_add.add_argument("-n", "--note", default="", help="Optional note")
    p_add.add_argument("-d", "--date", default=None, help="YYYY-MM-DD (default: today)")

    p_list = sub.add_parser("list", help="List all expenses")
    p_list.add_argument("-c", "--category", help="Filter by category")
    p_list.add_argument("-m", "--month", help="Filter by month (YYYY-MM)")

    p_sum = sub.add_parser("summary", help="Totals per category")
    p_sum.add_argument("-m", "--month", help="Filter by month (YYYY-MM)")

    p_del = sub.add_parser("delete", help="Delete an expense by ID")
    p_del.add_argument("id", type=int, help="ID of the expense to delete")

    return parser


def main():
    args = build_parser().parse_args()
    try:
        if args.command == "add":
            add_expenses(args.amount, args.category, args.note, args.date)
        elif args.command == "list":
            list_expenses(args.category, args.month)
        elif args.command == "summary":
            show_summary(args.month)
        elif args.command == "delete":
            delete_expense(args.id)
    except ValueError as e:
        print(f"Error: {e}")
        sys.exit(1)



if __name__ == "__main__":
    main()
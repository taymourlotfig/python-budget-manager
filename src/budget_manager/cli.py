# cli.py — the command-line interface (only input/output here).
# Run from the budget-manager folder, for example:
#
# Release 1 (transactions saved in data/transactions.json):
#   python src/budget_manager/cli.py add 18.50 --category food --date 2026-09-04
#   python src/budget_manager/cli.py list --month 2026-09
#   python src/budget_manager/cli.py summary
#   python src/budget_manager/cli.py import data/sample_transactions.csv
#   python src/budget_manager/cli.py backup data/backup.json
#   python src/budget_manager/cli.py undo
#
# Release 2 (pandas analysis of a CSV file):
#   python src/budget_manager/cli.py analyse data/transactions.csv
#   python src/budget_manager/cli.py filter data/transactions.csv --month 2026-09 --category food
#   python src/budget_manager/cli.py export data/transactions.csv --out-dir reports
#
#   python src/budget_manager/cli.py --help

import argparse
import sys
from pathlib import Path

from services import add_transaction, filter_transactions, summarize, undo_last
from storage import load_transactions, save_transactions, backup_transactions, read_csv_rows
from storage import read_transactions_csv, write_report_csv
from analysis import (missing_columns, split_valid_invalid, overview, monthly_summary,
                      category_percentages, filtered_view)
import pandas as pd

DATA_FILE = "data/transactions.json"


def build_parser():
    """Describe every command and its arguments (argparse also adds --help)."""
    parser = argparse.ArgumentParser(description="Personal budget manager")
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", help="add one transaction")
    add.add_argument("amount", help="positive amount, e.g. 18.50")
    add.add_argument("--category", required=True, help="food, transport, rent, leisure, salary, other")
    add.add_argument("--date", required=True, help="YYYY-MM-DD")
    add.add_argument("--kind", default="expense", help="expense (default) or income")
    add.add_argument("--currency", default="EUR", help="EUR (default), USD or GBP")

    show = commands.add_parser("list", help="list transactions")
    show.add_argument("--month", help="only this month, e.g. 2026-09")
    show.add_argument("--category", help="only this category")

    commands.add_parser("summary", help="income, expenses, balance and totals per category")

    imp = commands.add_parser("import", help="import transactions from a CSV file")
    imp.add_argument("csv_file")

    backup = commands.add_parser("backup", help="save a copy of the data in a NEW file")
    backup.add_argument("destination")

    commands.add_parser("undo", help="remove the last transaction")

    # --- Release 2: pandas analysis of a CSV file ---
    analyse = commands.add_parser("analyse", help="check a CSV file and show the pandas reports")
    analyse.add_argument("csv_file", help="e.g. data/transactions.csv")

    view = commands.add_parser("filter", help="show the valid transactions of one month and/or category")
    view.add_argument("csv_file", help="e.g. data/transactions.csv")
    view.add_argument("--month", help="only this year-month, e.g. 2026-09")
    view.add_argument("--category", help="only this category, e.g. food")
    export = commands.add_parser("export", help="save the monthly summary and category ranking as CSV files")
    export.add_argument("csv_file", help="e.g. data/transactions.csv")
    export.add_argument("--out-dir", default="reports", help="folder for the reports (default: reports)")
    return parser



def load_valid_transactions(csv_file):
    """Read a CSV file for the analysis and check it. Returns (valid, invalid).

    Stops the program with a clear message (exit code 1) if the file is missing,
    empty, has missing columns, or has no valid transactions at all.
    """
    try:
        df = read_transactions_csv(csv_file)
    except FileNotFoundError:
        print(f"error: the file {csv_file} does not exist.", file=sys.stderr)
        sys.exit(1)
    except pd.errors.EmptyDataError:
        print(f"error: the file {csv_file} is empty (no header, no rows).", file=sys.stderr)
        sys.exit(1)

    missing = missing_columns(df)
    if missing:
        print(f"error: {csv_file} is missing these columns: {', '.join(missing)}. "
              f"Required: id, date, kind, category, amount, currency.", file=sys.stderr)
        sys.exit(1)
    if len(df) == 0:
        print(f"error: {csv_file} has a header but no transactions.", file=sys.stderr)
        sys.exit(1)

    valid, invalid = split_valid_invalid(df)
    print(f"{len(valid)} valid transactions, {len(invalid)} invalid "
          f"(invalid rows are skipped; the file itself is not changed).")
    for _, row in invalid.iterrows():
        print(f"  Line {row['line']}: {row['reason']}")
    if len(valid) == 0:
        print("error: there are no valid transactions to analyse.", file=sys.stderr)
        sys.exit(1)
    return valid, invalid

def main():
    args = build_parser().parse_args()
    transactions = load_transactions(DATA_FILE)

    if args.command == "add":
        new, errors = add_transaction(transactions, args.date, args.kind,
                                      args.category, args.amount, args.currency)
        if errors:
            for error in errors:
                print(f"error: {error}", file=sys.stderr)
            sys.exit(1)
        save_transactions(DATA_FILE, transactions)
        print(f"Added {new['id']}: {new['date']} {new['kind']} {new['category']} "
              f"{new['amount']:.2f} {new['currency']}")

    elif args.command == "list":
        selected = filter_transactions(transactions, args.month, args.category)
        if not selected:
            print("No transactions found.")
        for t in selected:
            print(f"{t['id']} | {t['date']} | {t['kind']} | {t['category']} | "
                  f"{t['amount']:.2f} {t['currency']}")

    elif args.command == "summary":
        s = summarize(transactions)
        print(f"Income:   {s['income']:.2f}")
        print(f"Expenses: {s['expenses']:.2f}")
        print(f"Balance:  {s['balance']:.2f}")
        for category, total in s["by_category"].items():
            print(f"  {category}: {total:.2f}")

    elif args.command == "import":
        if not Path(args.csv_file).exists():
            print(f"error: the file {args.csv_file} does not exist.", file=sys.stderr)
            sys.exit(1)
        rows = read_csv_rows(args.csv_file)
        added = 0
        rejected = 0
        for number, row in enumerate(rows, start=2):        # line 1 is the header
            new, errors = add_transaction(transactions, row.get("date", ""), row.get("kind", ""),
                                          row.get("category", ""), row.get("amount", ""),
                                          row.get("currency", "EUR"))
            if errors:
                rejected += 1
                for error in errors:
                    print(f"Row {number}: {error}", file=sys.stderr)
            else:
                added += 1
        save_transactions(DATA_FILE, transactions)
        print(f"Imported {added} transactions, rejected {rejected}.")

    elif args.command == "backup":
        if Path(args.destination).exists():
            print(f"error: {args.destination} already exists. Choose a new file name "
                  f"so the old backup is not overwritten.", file=sys.stderr)
            sys.exit(1)
        count = backup_transactions(DATA_FILE, args.destination)
        print(f"Backup saved to {args.destination} ({count} transactions).")

    elif args.command == "undo":
        removed = undo_last(transactions)
        if removed is None:
            print("error: there is nothing to undo.", file=sys.stderr)
            sys.exit(1)
        save_transactions(DATA_FILE, transactions)     # the file always matches the real state
        print(f"Removed {removed['id']}.")


    elif args.command == "analyse":
        valid, invalid = load_valid_transactions(args.csv_file)
        print("\n=== Overview (per currency) ===")
        print(overview(valid).to_string(index=False))
        print("\n=== Monthly summary ===")
        print(monthly_summary(valid).to_string(index=False))
        print("\n=== Expense ranking and share of expenses ===")
        print("(share = category expenses / total expenses of the SAME currency x 100)")
        print(category_percentages(valid).to_string(index=False))

    elif args.command == "filter":
        valid, invalid = load_valid_transactions(args.csv_file)
        selected = filtered_view(valid, args.month, args.category)
        if len(selected) == 0:
            print("No transactions match this filter.")
        else:
            columns = ["id", "date", "kind", "category", "amount", "currency"]
            print(f"\n=== {len(selected)} matching transactions ===")
            print(selected[columns].to_string(index=False))
            print("\n=== Totals for this selection (per currency) ===")
            print(overview(selected).to_string(index=False))

    elif args.command == "export":
        valid, invalid = load_valid_transactions(args.csv_file)
        out_dir = Path(args.out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)       # create the folder if needed
        reports = {
            out_dir / "monthly_summary.csv": monthly_summary(valid),
            out_dir / "category_ranking.csv": category_percentages(valid),
            out_dir / "invalid_rows.csv": invalid,
        }
        # Safety: never overwrite the original transaction file
        for path in reports:
            if path.resolve() == Path(args.csv_file).resolve():
                print(f"error: {path} is the input file. Choose another --out-dir "
                      f"so the original data is not overwritten.", file=sys.stderr)
                sys.exit(1)
        for path, report in reports.items():
            write_report_csv(report, path)
            print(f"Saved {path} ({len(report)} rows).")


if __name__ == "__main__":
    main()

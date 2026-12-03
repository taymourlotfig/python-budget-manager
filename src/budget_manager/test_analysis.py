# test_analysis.py — automated tests for the pandas analysis (Release 2).
# Plain assert, like test_budget.py. Run from the budget-manager folder:
#   python3 src/budget_manager/test_analysis.py

import pandas as pd

from analysis import (missing_columns, split_valid_invalid, overview, monthly_summary,
                      category_percentages, percentage, filtered_view)
from storage import read_transactions_csv, write_report_csv
from validation import validate_transaction


def load_valid(path):
    """Helper: read a CSV file and return only the valid rows."""
    valid, invalid = split_valid_invalid(read_transactions_csv(path))
    return valid


def test_normal_summary():
    # Normal case: the overview of the 24 sample transactions, EUR and USD kept separate.
    table = overview(load_valid("data/transactions.csv"))
    eur = table[table["currency"] == "EUR"].iloc[0]
    usd = table[table["currency"] == "USD"].iloc[0]
    assert eur["transactions"] == 21
    assert eur["income"] == 4700.0
    assert eur["expenses"] == 2616.19
    assert eur["balance"] == 2083.81
    assert usd["transactions"] == 3
    assert usd["income"] == 300.0
    assert usd["expenses"] == 115.0          # 75 + 40, never added to the EUR total


def test_monthly_summary():
    # Monthly grouping: one row per currency and year-month.
    table = monthly_summary(load_valid("data/transactions.csv"))
    assert len(table) == 5                   # EUR Sep, Oct, Nov + USD Oct, Nov
    september = table[(table["currency"] == "EUR") & (table["month"] == "2026-09")].iloc[0]
    assert september["expenses"] == 833.6    # 650 + 18.50 + 35 + 42.30 + 60 + 27.80
    assert september["balance"] == 666.4
    usd_november = table[(table["currency"] == "USD") & (table["month"] == "2026-11")].iloc[0]
    assert usd_november["income"] == 0.0     # no USD income that month -> 0, not empty
    assert usd_november["balance"] == -40.0


def test_filter():
    # Filter by month and category, by category only, and a month with no data.
    valid = load_valid("data/transactions.csv")
    september_food = filtered_view(valid, month="2026-09", category="food")
    assert list(september_food["id"]) == ["T003", "T005", "T007"]
    assert len(filtered_view(valid, category="Food")) == 8      # capital F still matches
    assert len(filtered_view(valid, month="2027-01")) == 0       # no crash, just empty


def test_category_percentages():
    # Share of expenses: denominator = total expenses of the SAME currency.
    table = category_percentages(load_valid("data/transactions.csv"))
    rent = table[(table["currency"] == "EUR") & (table["category"] == "rent")].iloc[0]
    assert rent["share_of_expenses_pct"] == 74.5    # 1950 / 2616.19 * 100
    usd_leisure = table[(table["currency"] == "USD") & (table["category"] == "leisure")].iloc[0]
    assert usd_leisure["share_of_expenses_pct"] == 65.2    # 75 / 115 * 100
    assert list(table["category"])[0] == "rent"      # ranking: highest first


def test_boundary_zero_expenses():
    # Boundary: total expenses = 0 -> "N/A" instead of dividing by zero.
    assert percentage(50, 0) == "N/A"
    valid = load_valid("data/transactions.csv")
    only_income = valid[valid["kind"] == "income"]
    table = category_percentages(only_income)
    assert list(table["share_of_expenses_pct"]) == ["N/A", "N/A"]   # one row for EUR, one for USD


def test_invalid_data():
    # Invalid data: duplicate ID, invalid date and invalid amounts are found and explained.
    df = read_transactions_csv("data/invalid_transactions.csv")
    valid, invalid = split_valid_invalid(df)
    assert len(valid) == 3
    assert len(invalid) == 12
    assert list(valid["id"]) == ["T101", "T102", "T114"]
    assert list(invalid["line"])[:2] == [4, 5]                   # BOTH T103 rows are rejected
    assert "duplicate ID" in invalid.iloc[0]["reason"]
    date_row = invalid[invalid["id"] == "T104"].iloc[0]
    assert date_row["reason"].startswith("date '2026-09-31'")
    amount_row = invalid[invalid["id"] == "T105"].iloc[0]
    assert "must be > 0" in amount_row["reason"]
    assert len(df) == 15          # the original data is not changed: still 15 rows
    huge = "1" + "0" * 400        # Python turns this number into infinity
    assert "finite" in validate_transaction("2026-09-04", "expense", "food", huge, "EUR")[0]
    spaced = pd.DataFrame({"id": ["T001", " T001"], "date": ["2026-09-01", "2026-09-02"],
                           "kind": ["income", "income"], "category": ["salary", "salary"],
                           "amount": ["10", "20"], "currency": ["EUR", "EUR"]})
    valid_spaced, invalid_spaced = split_valid_invalid(spaced)
    assert len(invalid_spaced) == 2   # "T001" and " T001" are the same ID -> both rejected


def test_missing_columns():
    # Schema check: a table without amount and currency is reported clearly.
    df = pd.DataFrame({"id": ["T001"], "date": ["2026-09-01"], "kind": ["income"], "category": ["salary"]})
    assert missing_columns(df) == ["amount", "currency"]
    assert missing_columns(read_transactions_csv("data/transactions.csv")) == []


def test_export_read_back():
    # Export: write the monthly summary, read it back, and get the same data.
    path = "reports/test_export_check.csv"       # ignored by .gitignore
    table = monthly_summary(load_valid("data/transactions.csv"))
    write_report_csv(table, path)
    back = pd.read_csv(path)
    assert list(back.columns) == ["currency", "month", "income", "expenses", "balance"]
    assert len(back) == 5
    assert back.iloc[0]["expenses"] == 833.6
    assert back.iloc[4]["balance"] == -40.0


if __name__ == "__main__":
    test_normal_summary()
    test_monthly_summary()
    test_filter()
    test_category_percentages()
    test_boundary_zero_expenses()
    test_invalid_data()
    test_missing_columns()
    test_export_read_back()
    print("All 8 tests passed.")
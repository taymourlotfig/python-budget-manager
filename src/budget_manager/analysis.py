# analysis.py — the pandas analysis (Release 2).
# No print(), no input(), no files here: DataFrame in -> results out.
# That is why every function can be tested with assert.

import pandas as pd

from validation import validate_transaction, is_valid_id

# The Practice 1 schema: every transaction must have these 6 columns.
REQUIRED_COLUMNS = ["id", "date", "kind", "category", "amount", "currency"]


def missing_columns(df):
    """Return the list of required columns that are not in the DataFrame ([] = all present)."""
    missing = []
    for column in REQUIRED_COLUMNS:
        if column not in df.columns:
            missing.append(column)
    return missing


def split_valid_invalid(df):
    """Check every row and split the data into (valid, invalid).

    valid   = rows that pass every check, cleaned for the analysis
              (amount as a number + a new 'month' column).
    invalid = one line per bad row: its line number in the file, its id and why.
    The DataFrame that was passed in is NOT changed.
    """
    # True for EVERY row whose id appears more than once (keep=False marks all copies)
    is_duplicate = df["id"].duplicated(keep=False)

    valid_indexes = []
    invalid_rows = []
    for index, row in df.iterrows():
        errors = validate_transaction(row["date"], row["kind"], row["category"],
                                      row["amount"], row["currency"])
        if not is_valid_id(row["id"]):
            errors.insert(0, f"id '{row['id']}' must look like T001 (T followed by digits).")
        if is_duplicate[index]:
            errors.insert(0, f"id '{row['id']}' is used more than once (duplicate ID).")

        if errors:
            # +2 because line 1 of the file is the header and pandas starts counting at 0
            invalid_rows.append({"line": index + 2, "id": row["id"], "reason": " ".join(errors)})
        else:
            valid_indexes.append(index)

    valid = df.loc[valid_indexes].copy()          # .copy() so the original stays untouched
    valid["kind"] = valid["kind"].str.strip().str.lower()
    valid["category"] = valid["category"].str.strip().str.lower()
    valid["currency"] = valid["currency"].str.strip().str.upper()
    valid["date"] = valid["date"].str.strip()
    valid["amount"] = valid["amount"].astype(float)
    valid["month"] = valid["date"].str[:7]        # "2026-09-04" -> "2026-09"

    invalid = pd.DataFrame(invalid_rows, columns=["line", "id", "reason"])
    return valid, invalid


def income_expense_table(valid, group_columns):
    """Total income, expenses and balance for each group.

    group_columns is a list, e.g. ["currency"] or ["currency", "month"].
    Currency is always one of the groups, so EUR and USD are never added together.
    """
    income = valid[valid["kind"] == "income"].groupby(group_columns)["amount"].sum()
    expenses = valid[valid["kind"] == "expense"].groupby(group_columns)["amount"].sum()

    table = pd.DataFrame({"income": income, "expenses": expenses}).fillna(0)
    table["balance"] = table["income"] - table["expenses"]
    return table.round(2).reset_index()


def overview(valid):
    """Per currency: number of transactions, total income, total expenses and balance."""
    table = income_expense_table(valid, ["currency"])
    counts = valid.groupby("currency").size()          # how many rows per currency
    table.insert(1, "transactions", table["currency"].map(counts))
    return table


def monthly_summary(valid):
    """Per currency and year-month: income, expenses and balance."""
    return income_expense_table(valid, ["currency", "month"])
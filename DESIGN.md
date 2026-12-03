# Design Rationale

## Release 1 — command-line core

I split the program into layers so each file has one job: `cli.py` only reads the command and
prints results, `services.py` holds the budget rules (add, filter, summarize, undo), `storage.py`
only reads and writes files, and `validation.py` checks every input in one place. Because the
business logic in `services.py` never uses `input()`, `print()` or files, I can test it directly
with `assert` without running the command line. All validation happens at the two entry points
(the `add` command and the CSV `import`), and it returns clear messages such as
"Row 5: amount '-12' must be > 0" instead of silently fixing the data, so the user knows exactly
what to correct. The trade-off is a few more files for a small program, but every rule lives in
one obvious place. For `undo`, the program saves the file immediately after removing the
transaction, so the data on disk always matches the real state, even if the program is closed
and opened again.

## Release 2 — pandas analysis

**Cleaning decision: duplicate IDs and invalid rows.** When the same ID appears more than once
(also when it only differs by spaces, like `T001` and ` T001`), the program rejects *all* the rows
with that ID instead of keeping the first one. It cannot know which copy is the correct
transaction, so keeping one would be a silent guess. In the same way, invalid rows are never fixed
or deleted from the file: they are listed with their line number and the reason, and only the
valid rows go into the analysis. The only cleaning applied to valid rows is unambiguous formatting:
spaces are removed, kind and category are written in lower case and the currency in upper case,
so `Food` and `food` count as the same category.

**Architectural choice: the analysis returns results, only the CLI prints.** All pandas
calculations are in `analysis.py`. Every function takes a DataFrame and returns the result
(a DataFrame, a list or a number); it never prints, asks for input or opens files. `storage.py`
reads and writes the CSV files, and `cli.py` only shows the results and the error messages.
Because of this, `test_analysis.py` can check the exact numbers with `assert` without running the
command line, and the same `monthly_summary` result is used for the screen (`analyse`) and for the
file (`export`), so the two can never disagree. Every total is also grouped by currency, so EUR
and USD are never added together.
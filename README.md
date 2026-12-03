# Personal Budget Manager

A command-line tool to record and analyse personal income and expenses.

- Release 1 (Practice 1): add, list, summarise, import, back up and undo transactions, saved in `data/transactions.json`.
- Release 2 (Practice 2): a pandas analysis of a transactions CSV file.

Reviewed version: commit `ADD-COMMIT-ID-HERE`

## 1. Setup

You need Python 3 (tested with 3.9) and pandas (tested with 2.3.3). Run every command from the `budget-manager` folder.

```
python3 -m pip install pandas
```

## 2. Release 1 commands

```
python3 src/budget_manager/cli.py add 18.50 --category food --date 2026-09-15
python3 src/budget_manager/cli.py list --month 2026-09
python3 src/budget_manager/cli.py summary
python3 src/budget_manager/cli.py import data/sample_transactions.csv
python3 src/budget_manager/cli.py backup data/backup-2026-09.json
python3 src/budget_manager/cli.py undo
```

## 3. Release 2: pandas analysis

### Data
The analysis reads a CSV file directly with pandas instead of the Release 1 JSON file (the professor confirmed this is fine). The file needs the columns `id,date,kind,category,amount,currency`.

- `data/transactions.csv`: 24 valid transactions, September to November 2026, EUR and USD.
- `data/invalid_transactions.csv`: 3 valid rows and 12 invalid ones (duplicate ID, invalid date, invalid amounts, etc.).

### Validation rules
- `id`: `T` followed by digits, and unique. If an ID appears twice, both rows are rejected because we cannot know which one is correct.
- `date`: a real date in `YYYY-MM-DD` format.
- `kind`: `expense` or `income`. `category`: food, transport, rent, leisure, salary or other. `currency`: EUR, USD or GBP.
- `amount`: a positive, finite number.

Invalid rows are listed with their line number and the reason, and left out of the analysis. The original file is never changed. A missing file, an empty file, missing columns or no valid rows stop the program with a clear message.

### Analyse
```
python3 src/budget_manager/cli.py analyse data/transactions.csv
```
```
=== Overview (per currency) ===
currency  transactions  income  expenses  balance
     EUR            21  4700.0   2616.19  2083.81
     USD             3   300.0    115.00   185.00

=== Monthly summary ===
currency   month  income  expenses  balance
     EUR 2026-09  1500.0    833.60   666.40
     EUR 2026-10  1700.0    891.60   808.40
     EUR 2026-11  1500.0    890.99   609.01
     USD 2026-10   300.0     75.00   225.00
     USD 2026-11     0.0     40.00   -40.00

=== Expense ranking and share of expenses ===
currency  category  total_expenses  share_of_expenses_pct
     EUR      rent         1950.00                   74.5
     EUR      food          246.20                    9.4
     ...
```
Currencies are never added together. The category percentage is the category's expenses divided by the total expenses of the same currency, times 100. If that total is 0, it shows `N/A`.

With the invalid file, each bad row is explained:
```
python3 src/budget_manager/cli.py analyse data/invalid_transactions.csv
```
```
3 valid transactions, 12 invalid (invalid rows are skipped; the file itself is not changed).
  Line 4: id 'T103' is used more than once (duplicate ID).
  Line 6: date '2026-09-31' is not a valid date in the format YYYY-MM-DD (e.g. 2026-09-04).
  Line 7: amount '-12' must be > 0 (negative amounts are not allowed).
  ...
```

### Filter
By year-month and/or category:
```
python3 src/budget_manager/cli.py filter data/transactions.csv --month 2026-09 --category food
```
```
=== 3 matching transactions ===
  id       date    kind category  amount currency
T003 2026-09-04 expense     food    18.5      EUR
T005 2026-09-12 expense     food    42.3      EUR
T007 2026-09-25 expense     food    27.8      EUR
```

### Export
```
python3 src/budget_manager/cli.py export data/transactions.csv
```
```
Saved reports/monthly_summary.csv (5 rows).
Saved reports/category_ranking.csv (7 rows).
Saved reports/invalid_rows.csv (0 rows).
```
The reports go to the `reports/` folder and never overwrite the original file. Example exports are in `reports/` and `reports/invalid_example/`.

## 4. Tests

```
python3 src/budget_manager/test_analysis.py
python3 src/budget_manager/test_budget.py
```
Expected: `All 8 tests passed.` and `All 9 tests passed.`

The Release 2 tests check a normal summary, the monthly summary, a filter, the category percentages, a boundary case (no expenses gives `N/A`), invalid data (duplicate ID, invalid date and amounts), missing columns, and an export that is read back.

## 5. Interpretation

- Rent is 1950.00 of 2616.19 EUR of expenses, so 74.5% of EUR spending. Food comes second with only 9.4%.
- The EUR balance is positive every month. It is highest in October (808.40 EUR, because of 200 EUR of extra income) and lowest in November (609.01 EUR).
- Limitation: the data is small and made up (24 transactions over 3 months, only 3 in USD), so these results describe the example, not real spending.

## 6. Known limitations

- Currencies are not converted, so there is no combined total.
- Percentages are rounded to 1 decimal, so they may add up to 99.9 instead of 100.
- 29 February is accepted every year.
- Amounts with a thousands separator (`1,500`) are not accepted.
---
name: financial-model-auditor-and-cleaner
description: >-
  Use for financial spreadsheet cleanup, CSV and Excel data hygiene,
  duplicate headers, blank/error cells, invalid numeric data, broken
  subtotals, and balance-sheet equation reconciliation.
license: MIT
---

# Financial Model Auditor and Cleaner

## Objective & Business Value

Detect spreadsheet quality problems and compare reported subtotals and balance
sheets with supplied component data, without silently changing source values.

## Required Inputs

Provide `currency`, optional non-negative `tolerance`, and `model_checks` with
`subtotals` (named signed `components` and `reported_total`) and `balances`
(named `assets`, `liabilities`, and `equity`). Optional `data_file` may point
to a `.csv`, `.xlsx`, or `.xlsm` file relative to the JSON input file.
`numeric_columns` maps each sheet name (CSV sheet name is `CSV`) to required
numeric column names.

## Financial Methodology & Formulas

- Subtotal difference = reported total − sum of signed component values.
- Balance-sheet difference = assets − liabilities − equity.
- A check passes if the absolute difference is within `tolerance`.
- Spreadsheet audit reports row/column counts, blank cells, duplicate headers,
  known spreadsheet error values, and non-numeric entries in designated
  numeric columns.

## Execution Workflow

1. Preserve an untouched source copy; confirm reporting currency, sign
   conventions, and permitted rounding tolerance.
2. Run:
   `python .github/skills/financial-model-auditor-and-cleaner/scripts/calculator.py --input .github/skills/financial-model-auditor-and-cleaner/examples/sample_input.json`
3. Review each flagged cell and reconciliation with the source model owner;
   correct source data only through an auditable change process.

## Edge-Case Guardrails

- Supports CSV, XLSX, and XLSM input; unsupported formats and unreadable files
  produce explicit errors.
- Numeric parsing checks only columns the caller explicitly designates;
  formulas are not recalculated by this tool.
- A missing or malformed input is not treated as a passing check. The tool
  reports observed issues and does not automatically clean or overwrite files.
- Differences within tolerance are not proof that accounting treatment or
  source data are correct.

## Output Presentation Standard

Lead with overall status and counts of subtotal, balance, and spreadsheet
issues. Include a Markdown reconciliation table and list affected sheets,
columns, and row numbers where available.

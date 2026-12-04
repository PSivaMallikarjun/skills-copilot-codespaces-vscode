#!/usr/bin/env python3
"""Audit spreadsheet hygiene, financial subtotals, and balance-sheet equations."""

import argparse
import json
import math
import sys
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook


ERROR_TOKENS = {"#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "#NULL!"}


def finite(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be finite.")
    return float(value)


def audit_subtotals(checks, tolerance):
    results = []
    for index, item in enumerate(checks):
        if not isinstance(item, dict) or not isinstance(item.get("components"), list) or not item["components"]:
            raise ValueError(f"subtotals[{index}] needs a name and a non-empty components array.")
        components = [finite(value, f"subtotals[{index}].components") for value in item["components"]]
        reported = finite(item.get("reported_total"), f"subtotals[{index}].reported_total")
        calculated = sum(components)
        difference = reported - calculated
        results.append({
            "name": item.get("name", f"Subtotal {index + 1}"),
            "calculated_total": calculated,
            "reported_total": reported,
            "difference": difference,
            "status": "pass" if abs(difference) <= tolerance else "mismatch",
        })
    return results


def audit_balances(checks, tolerance):
    results = []
    for index, item in enumerate(checks):
        if not isinstance(item, dict):
            raise ValueError(f"balances[{index}] must be an object.")
        assets = finite(item.get("assets"), f"balances[{index}].assets")
        liabilities = finite(item.get("liabilities"), f"balances[{index}].liabilities")
        equity = finite(item.get("equity"), f"balances[{index}].equity")
        difference = assets - liabilities - equity
        results.append({
            "name": item.get("name", f"Balance sheet {index + 1}"),
            "assets": assets,
            "liabilities_plus_equity": liabilities + equity,
            "difference": difference,
            "status": "pass" if abs(difference) <= tolerance else "mismatch",
        })
    return results


def audit_file(path, numeric_columns):
    suffix = path.suffix.casefold()
    if suffix == ".csv":
        if path.stat().st_size == 0:
            raise ValueError("CSV file is empty and has no header row.")
        sheets = {"CSV": pd.read_csv(path, dtype=object, keep_default_na=False)}
        raw_headers = {"CSV": list(pd.read_csv(path, header=None, nrows=1, dtype=object).iloc[0])}
        workbook_errors = {"CSV": []}
        formula_counts = {"CSV": 0}
    elif suffix in {".xlsx", ".xlsm"}:
        workbook = pd.ExcelFile(path)
        sheets = {name: pd.read_excel(workbook, sheet_name=name, dtype=object) for name in workbook.sheet_names}
        raw_headers = {}
        for name in workbook.sheet_names:
            first = pd.read_excel(workbook, sheet_name=name, header=None, nrows=1, dtype=object)
            raw_headers[name] = [] if first.empty else first.iloc[0].tolist()
        formula_workbook = load_workbook(path, data_only=False, read_only=True)
        workbook_errors = {}
        formula_counts = {}
        for sheet in formula_workbook.worksheets:
            sheet_errors = []
            formula_count = 0
            for row in sheet.iter_rows():
                for cell in row:
                    if cell.data_type == "f":
                        formula_count += 1
                        if "#REF!" in str(cell.value).upper():
                            sheet_errors.append(f"{cell.coordinate}: broken #REF! formula")
                    elif cell.data_type == "e" or (isinstance(cell.value, str) and cell.value.strip().upper() in ERROR_TOKENS):
                        sheet_errors.append(f"{cell.coordinate}: {cell.value}")
            workbook_errors[sheet.title] = sheet_errors
            formula_counts[sheet.title] = formula_count
    else:
        raise ValueError("data_file must be a .csv, .xlsx, or .xlsm file.")
    audits = []
    for name, frame in sheets.items():
        labels = [str(value).strip().casefold() for value in raw_headers.get(name, []) if str(value).strip()]
        duplicates = sorted({label for label in labels if labels.count(label) > 1})
        blank_mask = frame.isna() | frame.apply(lambda column: column.map(lambda value: isinstance(value, str) and not value.strip()))
        error_cells = list(workbook_errors.get(name, []))
        for row_idx, row in frame.iterrows():
            for column, value in row.items():
                if isinstance(value, str) and value.strip().upper() in ERROR_TOKENS and not any(str(column) in issue for issue in error_cells):
                    error_cells.append(f"row {row_idx + 2}, column {column}")
        column_errors = []
        for column in numeric_columns.get(name, []):
            if column not in frame.columns:
                column_errors.append({"column": column, "issue": "required numeric column missing"})
                continue
            values = frame[column]
            nonblank = ~values.map(lambda value: pd.isna(value) or (isinstance(value, str) and not value.strip()))
            parsed = pd.to_numeric(values, errors="coerce")
            invalid = nonblank & parsed.isna()
            if invalid.any():
                column_errors.append({"column": column, "issue": "non-numeric cells", "rows": [int(index) + 2 for index in values[invalid].index]})
        audits.append({
            "sheet": name,
            "rows": int(len(frame)),
            "columns": int(len(frame.columns)),
            "blank_cells": int(blank_mask.to_numpy().sum()),
            "duplicate_headers": duplicates,
            "formula_error_cells": error_cells,
            "formula_cells": formula_counts.get(name, 0),
            "numeric_column_issues": column_errors,
        })
    return audits


def calculate(data, input_dir):
    if not isinstance(data, dict):
        raise ValueError("Input must be a JSON object.")
    currency = data.get("currency")
    if not isinstance(currency, str) or not currency.strip():
        raise ValueError("currency must be a non-empty unit label.")
    tolerance = finite(data.get("tolerance", 1e-6), "tolerance")
    if tolerance < 0:
        raise ValueError("tolerance must be non-negative.")
    checks = data.get("model_checks", {})
    if not isinstance(checks, dict):
        raise ValueError("model_checks must be an object.")
    subtotals = audit_subtotals(checks.get("subtotals", []), tolerance)
    balances = audit_balances(checks.get("balances", []), tolerance)
    spreadsheet_audit = []
    data_file = data.get("data_file")
    if data_file is not None:
        if not isinstance(data_file, str) or not data_file.strip():
            raise ValueError("data_file must be a non-empty path.")
        file_path = Path(data_file)
        if not file_path.is_absolute():
            file_path = input_dir / file_path
        numeric_columns = data.get("numeric_columns", {})
        if not isinstance(numeric_columns, dict) or any(not isinstance(value, list) for value in numeric_columns.values()):
            raise ValueError("numeric_columns must map sheet names to arrays of column names.")
        spreadsheet_audit = audit_file(file_path, numeric_columns)
    mismatches = sum(item["status"] != "pass" for item in subtotals + balances)
    spreadsheet_issues = sum(
        bool(row["blank_cells"] or row["duplicate_headers"] or row["formula_error_cells"] or row["numeric_column_issues"])
        for row in spreadsheet_audit
    )
    return {
        "currency": currency,
        "tolerance": tolerance,
        "subtotals": subtotals,
        "balance_sheets": balances,
        "spreadsheet_audit": spreadsheet_audit,
        "summary": {
            "subtotal_mismatches": sum(row["status"] != "pass" for row in subtotals),
            "balance_mismatches": sum(row["status"] != "pass" for row in balances),
            "sheets_with_data_quality_issues": spreadsheet_issues,
            "overall_status": "issues_found" if mismatches or spreadsheet_issues else "pass",
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="Path to JSON assumptions.")
    args = parser.parse_args()
    try:
        result = calculate(json.loads(args.input.read_text(encoding="utf-8")), args.input.resolve().parent)
    except (OSError, json.JSONDecodeError, TypeError, ValueError, OverflowError, ImportError) as error:
        print(f"Input/calculation error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    summary = result["summary"]
    print(f"\nExecutive summary — {result['currency']} | Status: {summary['overall_status']} | Subtotal mismatches: {summary['subtotal_mismatches']} | Balance mismatches: {summary['balance_mismatches']}")
    print("\n| Check | Calculated | Reported / required | Difference | Status |")
    print("|---|---:|---:|---:|---|")
    for row in result["subtotals"]:
        print(f"| {row['name']} | {row['calculated_total']:,.2f} | {row['reported_total']:,.2f} | {row['difference']:,.2f} | {row['status']} |")
    for row in result["balance_sheets"]:
        print(f"| {row['name']} | {row['assets']:,.2f} | {row['liabilities_plus_equity']:,.2f} | {row['difference']:,.2f} | {row['status']} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

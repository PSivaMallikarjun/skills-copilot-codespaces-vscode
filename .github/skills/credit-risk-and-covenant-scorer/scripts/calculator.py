#!/usr/bin/env python3
"""Calculate borrower leverage, coverage, Altman Z, and quarterly covenant headroom."""

import argparse
import json
import math
import sys
from pathlib import Path


NONNEGATIVE_FIELDS = {
    "total_debt", "cash", "interest_expense", "scheduled_principal",
    "revenue", "total_assets", "market_equity", "total_liabilities",
    "current_assets", "current_liabilities",
}
REQUIRED_FIELDS = NONNEGATIVE_FIELDS | {
    "cfads", "ebitda", "retained_earnings", "ebit",
}


def finite(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be finite.")
    return float(value)


def ratio(numerator, denominator):
    return numerator / denominator if denominator > 0 else None


def calculate(data):
    if not isinstance(data, dict):
        raise ValueError("Input must be a JSON object.")
    currency = data.get("currency")
    if not isinstance(currency, str) or not currency.strip():
        raise ValueError("currency must be a non-empty unit label.")
    covenants = data.get("covenants")
    if not isinstance(covenants, dict):
        raise ValueError("covenants must be an object.")
    max_leverage = finite(covenants.get("maximum_net_debt_to_ebitda"), "maximum_net_debt_to_ebitda")
    min_dscr = finite(covenants.get("minimum_dscr"), "minimum_dscr")
    min_interest_cover = finite(covenants.get("minimum_interest_coverage"), "minimum_interest_coverage")
    if min_dscr < 0 or min_interest_cover < 0:
        raise ValueError("Minimum covenant ratios must be non-negative.")
    quarters = data.get("quarters")
    if not isinstance(quarters, list) or not quarters:
        raise ValueError("quarters must be a non-empty array.")
    results = []
    for index, quarter in enumerate(quarters):
        if not isinstance(quarter, dict):
            raise ValueError(f"quarters[{index}] must be an object.")
        period = quarter.get("period")
        if not isinstance(period, str) or not period.strip():
            raise ValueError(f"quarters[{index}].period must be a non-empty label.")
        missing = REQUIRED_FIELDS - quarter.keys()
        if missing:
            raise ValueError(f"quarters[{index}] is missing fields: {', '.join(sorted(missing))}.")
        values = {key: finite(quarter[key], f"quarters[{index}].{key}") for key in REQUIRED_FIELDS}
        if any(values[key] < 0 for key in NONNEGATIVE_FIELDS):
            raise ValueError(f"quarters[{index}] non-negative balance fields cannot be negative.")
        net_debt = values["total_debt"] - values["cash"]
        leverage = ratio(net_debt, values["ebitda"])
        debt_service = values["interest_expense"] + values["scheduled_principal"]
        dscr = ratio(values["cfads"], debt_service)
        interest_coverage = ratio(values["ebit"], values["interest_expense"])
        working_capital = values["current_assets"] - values["current_liabilities"]
        assets = values["total_assets"]
        z_score = None
        if assets > 0 and values["total_liabilities"] > 0:
            z_score = (
                1.2 * working_capital / assets
                + 1.4 * values["retained_earnings"] / assets
                + 3.3 * values["ebit"] / assets
                + 0.6 * values["market_equity"] / values["total_liabilities"]
                + values["revenue"] / assets
            )
        results.append({
            "period": period,
            "net_debt": net_debt,
            "net_debt_to_ebitda": leverage,
            "dscr": dscr,
            "interest_coverage": interest_coverage,
            "altman_z_score": z_score,
            "covenant_headroom": {
                "net_debt_to_ebitda": max_leverage - leverage if leverage is not None else None,
                "dscr": dscr - min_dscr if dscr is not None else None,
                "interest_coverage": interest_coverage - min_interest_cover if interest_coverage is not None else None,
            },
        })
    return {
        "currency": currency,
        "altman_z_variant": "Original public-company manufacturing Z-score; not the private-firm or non-manufacturer variant.",
        "covenants": covenants,
        "quarters": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="Path to JSON assumptions.")
    args = parser.parse_args()
    try:
        result = calculate(json.loads(args.input.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError, TypeError, ValueError, OverflowError) as error:
        print(f"Input/calculation error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    print(f"\nExecutive summary — {len(result['quarters'])} quarters | Currency: {result['currency']}")
    print("\n| Quarter | Net debt / EBITDA | DSCR | EBIT / interest | Altman Z | Leverage headroom | DSCR headroom |")
    print("|---|---:|---:|---:|---:|---:|---:|")
    for row in result["quarters"]:
        h = row["covenant_headroom"]
        value = lambda item: "n/a" if item is None else f"{item:.2f}x"
        z_score = "n/a" if row["altman_z_score"] is None else f"{row['altman_z_score']:.2f}"
        print(f"| {row['period']} | {value(row['net_debt_to_ebitda'])} | {value(row['dscr'])} | {value(row['interest_coverage'])} | {z_score} | {value(h['net_debt_to_ebitda'])} | {value(h['dscr'])} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

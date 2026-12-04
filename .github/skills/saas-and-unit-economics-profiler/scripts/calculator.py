#!/usr/bin/env python3
"""SaaS customer unit economics, retention, growth, and burn efficiency."""

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np


def num(data, key, low=None, high=None):
    value = data.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{key} must be a finite number.")
    value = float(value)
    if low is not None and value < low:
        raise ValueError(f"{key} must be at least {low}.")
    if high is not None and value > high:
        raise ValueError(f"{key} must be at most {high}.")
    return value


def calculate(data):
    if not isinstance(data, dict):
        raise ValueError("Input must be a JSON object.")
    currency = data.get("currency")
    if not isinstance(currency, str) or not currency.strip():
        raise ValueError("currency must be a non-empty unit label.")
    arpu = num(data, "monthly_arpu", 0)
    gross_margin = num(data, "gross_margin_pct", 0, 1)
    churn = num(data, "monthly_logo_churn_pct", 0, 1)
    cac = num(data, "cac", 0.000001)
    starting_mrr = num(data, "starting_mrr", 0)
    expansion = num(data, "expansion_mrr", 0)
    contraction = num(data, "contraction_mrr", 0)
    churned = num(data, "churned_mrr", 0)
    ending_mrr = num(data, "ending_mrr", 0)
    arr_growth = num(data, "arr_growth_pct")
    ebitda_margin = num(data, "ebitda_margin_pct")
    net_burn = num(data, "net_burn")
    net_new_arr = num(data, "net_new_arr")

    ltv = arpu * gross_margin / churn if churn > 0 else None
    monthly_gross_profit = arpu * gross_margin
    payback = cac / monthly_gross_profit if monthly_gross_profit > 0 else None
    ndr = (
        float(np.sum([starting_mrr, expansion, -contraction, -churned])) / starting_mrr
        if starting_mrr > 0
        else None
    )
    ltv_cac = ltv / cac if ltv is not None else None
    burn_multiple = net_burn / net_new_arr if net_new_arr != 0 else None
    rule_of_40_points = (arr_growth + ebitda_margin) * 100
    calculated_ending_mrr = starting_mrr + expansion - contraction - churned

    metrics = [
        ("Gross-margin LTV", ltv, currency, "unbounded at zero churn" if churn == 0 else "ok"),
        ("LTV / CAC", ltv_cac, "x", "unavailable at zero churn" if ltv_cac is None else "ok"),
        ("CAC payback", payback, "months", "unavailable at zero gross profit" if payback is None else "ok"),
        ("NDR", ndr, "%", "unavailable at zero starting MRR" if ndr is None else "ok"),
        ("ARR growth", arr_growth, "%", "ok"),
        ("EBITDA margin", ebitda_margin, "%", "ok"),
        ("Rule of 40", rule_of_40_points, "percentage points", "ok"),
        ("Burn multiple", burn_multiple, "x", "unavailable at zero net new ARR" if burn_multiple is None else "ok"),
    ]
    return {
        "currency": currency,
        "metrics": {
            "gross_margin_adjusted_ltv": ltv,
            "ltv_cac": ltv_cac,
            "cac_payback_months": payback,
            "net_dollar_retention": ndr,
            "arr_growth_pct": arr_growth,
            "ebitda_margin_pct": ebitda_margin,
            "rule_of_40_pct_points": rule_of_40_points,
            "burn_multiple": burn_multiple,
        },
        "ndr_reconciliation": {
            "calculated_ending_mrr": calculated_ending_mrr,
            "reported_ending_mrr": ending_mrr,
            "difference": ending_mrr - calculated_ending_mrr,
        },
        "presentation_rows": [
            {"metric": name, "value": value, "unit": unit, "status": status}
            for name, value, unit, status in metrics
        ],
    }


def display(value, unit):
    if value is None:
        return "n/a"
    if unit == "%":
        return f"{value:.2%}"
    if unit == "x":
        return f"{value:.2f}x"
    if unit == "months":
        return f"{value:.1f} months"
    return f"{value:,.2f} {unit}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="Path to JSON SaaS metrics.")
    args = parser.parse_args()
    try:
        result = calculate(json.loads(args.input.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError, TypeError, ValueError, OverflowError) as error:
        print(f"Input/calculation error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    print(f"\nExecutive summary — {result['currency']}")
    print("| Metric | Value | Unit | Status |")
    print("|---|---:|---|---|")
    for row in result["presentation_rows"]:
        print(f"| {row['metric']} | {display(row['value'], row['unit'])} | {row['unit']} | {row['status']} |")
    ndr_check = result["ndr_reconciliation"]
    print(f"\nNDR bridge: calculated ending MRR {ndr_check['calculated_ending_mrr']:,.2f}; reported {ndr_check['reported_ending_mrr']:,.2f}; difference {ndr_check['difference']:+,.2f}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

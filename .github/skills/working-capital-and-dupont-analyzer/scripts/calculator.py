#!/usr/bin/env python3
"""Working-capital efficiency and five-step DuPont ROE by period."""

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np


NUMERIC_FIELDS = ("revenue", "cogs", "net_income", "ebit", "ebt")
BALANCE_FIELDS = ("accounts_receivable", "inventory", "accounts_payable", "total_assets", "equity")


def finite(obj, key):
    value = obj.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{key} must be a finite number.")
    return float(value)


def ratio(numerator, denominator):
    return numerator / denominator if denominator else None


def calculate(data):
    if not isinstance(data, dict) or not isinstance(data.get("periods"), list) or not data["periods"]:
        raise ValueError("Input must contain a non-empty periods array.")
    currency = data.get("currency")
    if not isinstance(currency, str) or not currency.strip():
        raise ValueError("currency must be a non-empty unit label.")
    results = []
    for period in data["periods"]:
        if not isinstance(period, dict) or "year" not in period:
            raise ValueError("Every period must include a year.")
        values = {key: finite(period, key) for key in NUMERIC_FIELDS}
        if values["revenue"] <= 0 or values["cogs"] <= 0:
            raise ValueError(f"Year {period['year']}: revenue and COGS must be positive.")
        opening, closing = period.get("opening"), period.get("closing")
        if not isinstance(opening, dict) or not isinstance(closing, dict):
            raise ValueError(f"Year {period['year']}: opening and closing balances are required.")
        averages = {}
        for key in BALANCE_FIELDS:
            open_value = finite(opening, key)
            close_value = finite(closing, key)
            if key != "equity" and (open_value < 0 or close_value < 0):
                raise ValueError(f"Year {period['year']}: {key} cannot be negative.")
            averages[key] = float(np.mean([open_value, close_value]))

        dso = ratio(averages["accounts_receivable"], values["revenue"]) * 365 if values["revenue"] else None
        dio = ratio(averages["inventory"], values["cogs"]) * 365 if values["cogs"] else None
        dpo = ratio(averages["accounts_payable"], values["cogs"]) * 365 if values["cogs"] else None
        ccc = dso + dio - dpo if dso is not None and dio is not None and dpo is not None else None
        tax_burden = ratio(values["net_income"], values["ebt"])
        interest_burden = ratio(values["ebt"], values["ebit"])
        ebit_margin = ratio(values["ebit"], values["revenue"])
        asset_turnover = ratio(values["revenue"], averages["total_assets"])
        financial_leverage = ratio(averages["total_assets"], averages["equity"]) if averages["equity"] > 0 else None
        factors = [tax_burden, interest_burden, ebit_margin, asset_turnover, financial_leverage]
        dupont_roe = float(np.prod(factors)) if all(factor is not None for factor in factors) else None
        reported_roe = ratio(values["net_income"], averages["equity"]) if averages["equity"] > 0 else None
        results.append({
            "year": period["year"],
            "average_accounts_receivable": averages["accounts_receivable"],
            "average_inventory": averages["inventory"],
            "average_accounts_payable": averages["accounts_payable"],
            "dso_days": dso,
            "dio_days": dio,
            "dpo_days": dpo,
            "cash_conversion_cycle_days": ccc,
            "dupont": {
                "tax_burden": tax_burden,
                "interest_burden": interest_burden,
                "ebit_margin": ebit_margin,
                "asset_turnover": asset_turnover,
                "financial_leverage": financial_leverage,
                "roe": dupont_roe,
                "reported_roe": reported_roe,
                "reconciliation_difference": dupont_roe - reported_roe if dupont_roe is not None and reported_roe is not None else None,
                "status": "negative_or_zero_average_equity" if averages["equity"] <= 0 else "ok",
            },
        })
    return {"currency": currency, "periods": results}


def fmt(value, percent=False):
    if value is None:
        return "n/a"
    return f"{value:.2%}" if percent else f"{value:,.2f}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="Path to JSON period data.")
    args = parser.parse_args()
    try:
        result = calculate(json.loads(args.input.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError, TypeError, ValueError, OverflowError) as error:
        print(f"Input/calculation error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    print(f"\nExecutive summary — {result['currency']}")
    print("| Year | DSO | DIO | DPO | CCC |")
    print("|---:|---:|---:|---:|---:|")
    for row in result["periods"]:
        print(f"| {row['year']} | {fmt(row['dso_days'])} | {fmt(row['dio_days'])} | {fmt(row['dpo_days'])} | {fmt(row['cash_conversion_cycle_days'])} |")
    print("\n| Year | Tax burden | Interest burden | EBIT margin | Asset turnover | Financial leverage | DuPont ROE | Reported ROE | Difference |")
    print("|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for row in result["periods"]:
        d = row["dupont"]
        print(f"| {row['year']} | {fmt(d['tax_burden'], True)} | {fmt(d['interest_burden'], True)} | {fmt(d['ebit_margin'], True)} | {fmt(d['asset_turnover'])} | {fmt(d['financial_leverage'])} | {fmt(d['roe'], True)} | {fmt(d['reported_roe'], True)} | {fmt(d['reconciliation_difference'], True)} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

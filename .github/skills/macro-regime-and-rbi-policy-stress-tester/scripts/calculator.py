#!/usr/bin/env python3
"""Stress portfolio assets and debt under policy-rate, inflation, and FX shocks."""

import argparse
import json
import math
import sys
from pathlib import Path


def finite(value, name, minimum=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be finite.")
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} must be at least {minimum}.")
    return float(value)


def positions(data, key, liability=False):
    rows = data.get(key)
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{key} must be a non-empty array.")
    parsed = []
    for index, row in enumerate(rows):
        prefix = f"{key}[{index}]"
        if not isinstance(row, dict):
            raise ValueError(f"{prefix} must be an object.")
        name = row.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"{prefix}.name must be a non-empty string.")
        amount_key = "balance" if liability else "market_value"
        amount = finite(row.get(amount_key), f"{prefix}.{amount_key}", 0)
        if amount == 0:
            raise ValueError(f"{prefix}.{amount_key} must be positive.")
        duration = finite(row.get("modified_duration", 0), f"{prefix}.modified_duration", 0)
        inflation = finite(row.get("inflation_sensitivity", 0), f"{prefix}.inflation_sensitivity")
        fx_exposure = finite(row.get("fx_exposure", 0), f"{prefix}.fx_exposure")
        parsed.append({
            "name": name,
            "amount": amount,
            "modified_duration": duration,
            "inflation_sensitivity": inflation,
            "fx_exposure": fx_exposure,
            "debt_type": row.get("debt_type", "fixed") if liability else None,
            "floating_rate_beta": finite(row.get("floating_rate_beta", 0), f"{prefix}.floating_rate_beta", 0) if liability else 0,
        })
        if liability and parsed[-1]["debt_type"] not in {"fixed", "floating"}:
            raise ValueError(f"{prefix}.debt_type must be fixed or floating.")
    return parsed


def calculate(data):
    if not isinstance(data, dict):
        raise ValueError("Input must be a JSON object.")
    currency = data.get("currency")
    if not isinstance(currency, str) or not currency.strip():
        raise ValueError("currency must be a non-empty unit label.")
    assets = positions(data, "assets")
    liabilities = positions(data, "liabilities", liability=True)
    scenarios = data.get("scenarios")
    if not isinstance(scenarios, list) or not scenarios:
        raise ValueError("scenarios must be a non-empty array.")
    parsed_scenarios = []
    for index, scenario in enumerate(scenarios):
        if not isinstance(scenario, dict):
            raise ValueError(f"scenarios[{index}] must be an object.")
        name = scenario.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"scenarios[{index}].name must be a non-empty string.")
        parsed_scenarios.append({
            "name": name,
            "rbi_rate_change_bps": finite(scenario.get("rbi_rate_change_bps"), f"scenarios[{index}].rbi_rate_change_bps"),
            "inflation_change_pct": finite(scenario.get("inflation_change_pct"), f"scenarios[{index}].inflation_change_pct"),
            "fx_change_pct": finite(scenario.get("fx_change_pct"), f"scenarios[{index}].fx_change_pct"),
        })
    asset_total = sum(item["amount"] for item in assets)
    liability_total = sum(item["amount"] for item in liabilities)
    results = []
    for scenario in parsed_scenarios:
        rate_change = scenario["rbi_rate_change_bps"] / 10000.0
        inflation_change = scenario["inflation_change_pct"] / 100.0
        fx_change = scenario["fx_change_pct"] / 100.0
        asset_rows = []
        asset_pnl = 0.0
        for item in assets:
            rate_pnl = -item["amount"] * item["modified_duration"] * rate_change
            inflation_pnl = item["amount"] * item["inflation_sensitivity"] * inflation_change
            fx_pnl = item["fx_exposure"] * fx_change
            pnl = rate_pnl + inflation_pnl + fx_pnl
            asset_pnl += pnl
            asset_rows.append({"name": item["name"], "rate_pnl": rate_pnl, "inflation_pnl": inflation_pnl, "fx_pnl": fx_pnl, "total_pnl": pnl})
        liability_rows = []
        liability_value_change = interest_expense_change = 0.0
        for item in liabilities:
            rate_value_change = -item["amount"] * item["modified_duration"] * rate_change
            inflation_value_change = item["amount"] * item["inflation_sensitivity"] * inflation_change
            fx_value_change = item["fx_exposure"] * fx_change
            value_change = rate_value_change + inflation_value_change + fx_value_change
            interest_change = item["amount"] * item["floating_rate_beta"] * rate_change if item["debt_type"] == "floating" else 0.0
            liability_value_change += value_change
            interest_expense_change += interest_change
            liability_rows.append({
                "name": item["name"],
                "market_value_change": value_change,
                "annual_interest_expense_change": interest_change,
            })
        net_worth_change = asset_pnl - liability_value_change
        results.append({
            "scenario": scenario["name"],
            "asset_pnl": asset_pnl,
            "liability_market_value_change": liability_value_change,
            "net_worth_change": net_worth_change,
            "net_worth_change_pct_of_assets": net_worth_change / asset_total,
            "annual_interest_expense_change": interest_expense_change,
            "assets": asset_rows,
            "liabilities": liability_rows,
        })
    return {
        "currency": currency,
        "asset_value": asset_total,
        "liability_value": liability_total,
        "baseline_net_worth": asset_total - liability_total,
        "methodology": "First-order duration and linear sensitivity approximation; not a full revaluation or forecast.",
        "scenarios": results,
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
    print(f"\nExecutive summary — Assets: {result['asset_value']:,.2f} | Liabilities: {result['liability_value']:,.2f} | Baseline net worth: {result['baseline_net_worth']:,.2f} {result['currency']}")
    print("\n| Scenario | Asset P&L | Liability value change | Net-worth change | Annual interest expense change |")
    print("|---|---:|---:|---:|---:|")
    for row in result["scenarios"]:
        print(f"| {row['scenario']} | {row['asset_pnl']:,.2f} | {row['liability_market_value_change']:,.2f} | {row['net_worth_change']:,.2f} | {row['annual_interest_expense_change']:,.2f} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

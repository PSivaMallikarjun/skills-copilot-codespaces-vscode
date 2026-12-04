#!/usr/bin/env python3
"""Deterministic DCF valuation and WACC / terminal-growth sensitivity."""

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np


def number(obj, key, low=None, high=None):
    value = obj.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{key} must be a finite number.")
    value = float(value)
    if low is not None and value < low:
        raise ValueError(f"{key} must be at least {low}.")
    if high is not None and value > high:
        raise ValueError(f"{key} must be at most {high}.")
    return value


def value_at_rates(forecast, wacc, growth):
    if wacc <= 0 or growth >= wacc:
        return None
    periods = np.arange(1, len(forecast) + 1, dtype=float)
    pv_forecast = float(np.sum(forecast / np.power(1 + wacc, periods)))
    terminal_value = float(forecast[-1] * (1 + growth) / (wacc - growth))
    return pv_forecast + terminal_value / (1 + wacc) ** len(forecast)


def calculate(data):
    if not isinstance(data, dict):
        raise ValueError("Input must be a JSON object.")
    currency = data.get("currency")
    base_year = data.get("base_year")
    if not isinstance(currency, str) or not currency.strip():
        raise ValueError("currency must be a non-empty unit label.")
    if not isinstance(base_year, (str, int)):
        raise ValueError("base_year must be a string or integer.")

    base_ufcf = number(data, "base_ufcf")
    growth_rates = data.get("forecast_growth_rates")
    if not isinstance(growth_rates, list) or not growth_rates:
        raise ValueError("forecast_growth_rates must be a non-empty array.")
    growth = np.array(growth_rates, dtype=float)
    if not np.all(np.isfinite(growth)) or np.any(growth <= -1):
        raise ValueError("Forecast growth rates must be finite and greater than -100%.")

    risk_free = number(data, "risk_free_rate", 0)
    beta = number(data, "beta", 0)
    erp = number(data, "equity_risk_premium", 0)
    debt_cost = number(data, "pre_tax_cost_of_debt", 0)
    tax = number(data, "tax_rate", 0, 1)
    equity_weight = number(data, "equity_weight", 0, 1)
    debt_weight = number(data, "debt_weight", 0, 1)
    if not math.isclose(equity_weight + debt_weight, 1.0, abs_tol=1e-8):
        raise ValueError("equity_weight and debt_weight must sum to 1.")
    cost_of_equity = risk_free + beta * erp
    wacc = equity_weight * cost_of_equity + debt_weight * debt_cost * (1 - tax)
    terminal_growth = number(data, "terminal_growth_rate", -0.999)
    if wacc <= 0 or terminal_growth >= wacc:
        raise ValueError("WACC must be positive and greater than terminal growth.")

    forecast = base_ufcf * np.cumprod(1 + growth)
    periods = np.arange(1, len(forecast) + 1, dtype=float)
    pv_forecast = float(np.sum(forecast / np.power(1 + wacc, periods)))
    terminal_value = float(forecast[-1] * (1 + terminal_growth) / (wacc - terminal_growth))
    pv_terminal = terminal_value / (1 + wacc) ** len(forecast)
    enterprise_value = pv_forecast + pv_terminal

    sensitivity = data.get("sensitivity", {})
    if not isinstance(sensitivity, dict):
        raise ValueError("sensitivity must be a JSON object.")
    wacc_bps = sensitivity.get("wacc_bps", [-100, -50, 0, 50, 100])
    growth_bps = sensitivity.get("terminal_growth_bps", [-50, -25, 0, 25, 50])
    if not isinstance(wacc_bps, list) or not isinstance(growth_bps, list) or not wacc_bps or not growth_bps:
        raise ValueError("Sensitivity basis-point arrays must be non-empty.")
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in wacc_bps + growth_bps):
        raise ValueError("Sensitivity offsets must be finite numbers in basis points.")
    wacc_cases = [wacc + float(offset) / 10000 for offset in wacc_bps]
    growth_cases = [terminal_growth + float(offset) / 10000 for offset in growth_bps]
    matrix = [[value_at_rates(forecast, case_wacc, case_growth) for case_growth in growth_cases] for case_wacc in wacc_cases]

    years = [f"FY{int(base_year) + offset}" if str(base_year).isdigit() else f"{base_year}+{offset}" for offset in range(1, len(forecast) + 1)]
    return {
        "currency": currency,
        "assumptions": {
            "base_year": str(base_year),
            "cost_of_equity": cost_of_equity,
            "wacc": wacc,
            "terminal_growth_rate": terminal_growth,
        },
        "forecast": [{"year": year, "ufcf": float(cash_flow)} for year, cash_flow in zip(years, forecast)],
        "valuation": {
            "pv_forecast_ufcf": pv_forecast,
            "terminal_value": terminal_value,
            "pv_terminal_value": pv_terminal,
            "terminal_value_share_of_ev": pv_terminal / enterprise_value if enterprise_value else None,
            "enterprise_value": enterprise_value,
        },
        "sensitivity": {
            "wacc": wacc_cases,
            "terminal_growth": growth_cases,
            "enterprise_value": matrix,
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="Path to JSON assumptions.")
    args = parser.parse_args()
    try:
        data = json.loads(args.input.read_text(encoding="utf-8"))
        result = calculate(data)
    except (OSError, json.JSONDecodeError, TypeError, ValueError) as error:
        print(f"Input/calculation error: {error}", file=sys.stderr)
        return 2

    print(json.dumps(result, indent=2, allow_nan=False))
    print(f"\nExecutive summary — {result['currency']}")
    print(f"WACC: {result['assumptions']['wacc']:.2%} | Cost of equity: {result['assumptions']['cost_of_equity']:.2%}")
    print(f"Terminal growth: {result['assumptions']['terminal_growth_rate']:.2%}")
    print(f"PV forecast UFCF: {result['valuation']['pv_forecast_ufcf']:,.2f} | PV terminal value: {result['valuation']['pv_terminal_value']:,.2f}")
    terminal_share = result["valuation"]["terminal_value_share_of_ev"]
    print(f"Terminal value share of EV: {'n/a' if terminal_share is None else f'{terminal_share:.1%}'}")
    print(f"Enterprise value: {result['valuation']['enterprise_value']:,.2f}")
    print("\n| Forecast year | UFCF |")
    print("|---|---:|")
    for row in result["forecast"]:
        print(f"| {row['year']} | {row['ufcf']:,.2f} |")
    growth_headers = " | ".join(f"{rate:.2%}" for rate in result["sensitivity"]["terminal_growth"])
    print(f"\n| WACC \\ g | {growth_headers} |")
    print(f"|---|{'---:|' * len(result['sensitivity']['terminal_growth'])}")
    for wacc_case, row in zip(result["sensitivity"]["wacc"], result["sensitivity"]["enterprise_value"]):
        values = " | ".join("n/a" if item is None else f"{item:,.2f}" for item in row)
        print(f"| {wacc_case:.2%} | {values} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

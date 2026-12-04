#!/usr/bin/env python3
"""Capital budgeting returns, payback, and discount-rate sensitivity."""

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np


def rate(obj, key, floor=-0.999999):
    value = obj.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= floor:
        raise ValueError(f"{key} must be finite and greater than {floor:.6g}.")
    return float(value)


def all_irr_roots(cash_flows):
    coefficients = np.trim_zeros(np.array(cash_flows, dtype=float), "b")
    if len(coefficients) <= 1 or not (np.any(coefficients < 0) and np.any(coefficients > 0)):
        return []
    roots = np.roots(coefficients[::-1])
    results = []
    for root in roots:
        if abs(root.imag) > 1e-8 or root.real <= 0:
            continue
        candidate = 1 / float(root.real) - 1
        if candidate <= -1:
            continue
        residual = float(np.sum(coefficients / np.power(1 + candidate, np.arange(len(coefficients)))))
        scale = max(1.0, float(np.sum(np.abs(coefficients))))
        if abs(residual) <= 1e-6 * scale and all(abs(candidate - old) > 1e-7 for old in results):
            results.append(candidate)
    return sorted(results)


def calculate(data):
    if not isinstance(data, dict):
        raise ValueError("Input must be a JSON object.")
    currency = data.get("currency")
    if not isinstance(currency, str) or not currency.strip():
        raise ValueError("currency must be a non-empty unit label.")
    investment = data.get("initial_investment")
    if isinstance(investment, bool) or not isinstance(investment, (int, float)) or not math.isfinite(investment) or investment <= 0:
        raise ValueError("initial_investment must be finite and positive.")
    raw_flows = data.get("forecast_cash_flows")
    if not isinstance(raw_flows, list) or not raw_flows:
        raise ValueError("forecast_cash_flows must be a non-empty array.")
    if any(isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) for value in raw_flows):
        raise ValueError("Forecast cash flows must be finite numbers.")
    discount_rate = rate(data, "discount_rate")
    reinvestment_rate = rate(data, "reinvestment_rate")
    hurdle_rate = rate(data, "hurdle_rate")
    stress_rates = data.get("stress_discount_rates")
    if not isinstance(stress_rates, list) or not stress_rates:
        raise ValueError("stress_discount_rates must be a non-empty array.")
    if any(isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= -1 for value in stress_rates):
        raise ValueError("Stress rates must be finite and greater than -100%.")

    flows = np.array([-float(investment)] + [float(value) for value in raw_flows])
    periods = np.arange(len(flows), dtype=float)
    discounted_flows = flows / np.power(1 + discount_rate, periods)
    npv = float(np.sum(discounted_flows))
    positive_fv = sum(
        flow * (1 + reinvestment_rate) ** (len(raw_flows) - period)
        for period, flow in enumerate(raw_flows, start=1)
        if flow > 0
    )
    negative_pv = float(investment) + sum(
        -flow / (1 + discount_rate) ** period
        for period, flow in enumerate(raw_flows, start=1)
        if flow < 0
    )
    mirr = (positive_fv / negative_pv) ** (1 / len(raw_flows)) - 1 if positive_fv > 0 and negative_pv > 0 else None
    pv_inflows = sum(max(0.0, flow) / (1 + discount_rate) ** period for period, flow in enumerate(raw_flows, start=1))
    profitability_index = pv_inflows / negative_pv if negative_pv else None

    cumulative = -float(investment)
    discounted_payback = None
    payback_rows = [{"year": 0, "cash_flow": -float(investment), "discounted_cash_flow": -float(investment), "cumulative_discounted_cash_flow": cumulative}]
    for period, flow in enumerate(raw_flows, start=1):
        discounted = flow / (1 + discount_rate) ** period
        previous = cumulative
        cumulative += discounted
        payback_rows.append({
            "year": period,
            "cash_flow": float(flow),
            "discounted_cash_flow": discounted,
            "cumulative_discounted_cash_flow": cumulative,
        })
        if discounted_payback is None and previous < 0 <= cumulative and discounted > 0:
            discounted_payback = (period - 1) + (-previous / discounted)

    sensitivity = []
    for stress_rate in stress_rates:
        stressed_npv = float(np.sum(flows / np.power(1 + float(stress_rate), periods)))
        sensitivity.append({
            "discount_rate": float(stress_rate),
            "npv": stressed_npv,
            "meets_hurdle": stressed_npv >= 0,
        })
    irr_values = all_irr_roots(flows)
    hurdle_npv = float(np.sum(flows / np.power(1 + hurdle_rate, periods)))
    return {
        "currency": currency,
        "project_life_years": len(raw_flows),
        "npv": npv,
        "irr_values": irr_values,
        "irr_status": "none" if not irr_values else "unique" if len(irr_values) == 1 else "multiple",
        "mirr": mirr,
        "profitability_index": profitability_index,
        "discounted_payback_years": discounted_payback,
        "hurdle_rate": hurdle_rate,
        "npv_at_hurdle": hurdle_npv,
        "meets_hurdle": hurdle_npv >= 0,
        "cash_flow_schedule": payback_rows,
        "discount_rate_sensitivity": sensitivity,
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
    irr_text = ", ".join(f"{value:.2%}" for value in result["irr_values"]) or "unavailable"
    print(f"\nExecutive summary — {result['currency']} | NPV: {result['npv']:,.2f} | IRR(s): {irr_text}")
    mirr = "n/a" if result["mirr"] is None else f"{result['mirr']:.2%}"
    pi = "n/a" if result["profitability_index"] is None else f"{result['profitability_index']:.2f}x"
    payback = "n/a" if result["discounted_payback_years"] is None else f"{result['discounted_payback_years']:.2f} years"
    print(f"MIRR: {mirr} | PI: {pi} | Discounted payback: {payback}")
    print(f"Hurdle ({result['hurdle_rate']:.2%}): {'PASS' if result['meets_hurdle'] else 'FAIL'} | NPV at hurdle: {result['npv_at_hurdle']:,.2f}")
    print("\n| Year | Cash flow | Discounted flow | Cumulative discounted flow |")
    print("|---:|---:|---:|---:|")
    for row in result["cash_flow_schedule"]:
        print(f"| {row['year']} | {row['cash_flow']:,.2f} | {row['discounted_cash_flow']:,.2f} | {row['cumulative_discounted_cash_flow']:,.2f} |")
    print("\n| Stress discount rate | NPV | NPV hurdle |")
    print("|---:|---:|---|")
    for row in result["discount_rate_sensitivity"]:
        print(f"| {row['discount_rate']:.2%} | {row['npv']:,.2f} | {'PASS' if row['meets_hurdle'] else 'FAIL'} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Token, cloud TCO, capacity-value, and GenAI ROI business case."""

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
    requests = num(data, "monthly_requests", 0)
    input_tokens = num(data, "input_tokens_per_request", 0)
    output_tokens = num(data, "output_tokens_per_request", 0)
    input_price = num(data, "input_price_per_million_tokens", 0)
    output_price = num(data, "output_price_per_million_tokens", 0)
    cloud_fixed = num(data, "cloud_fixed_cost_monthly", 0)
    cloud_variable = num(data, "cloud_variable_cost_monthly", 0)
    support = num(data, "support_cost_annual", 0)
    implementation = num(data, "implementation_cost", 0)
    years = data.get("analysis_years")
    if isinstance(years, bool) or not isinstance(years, int) or years <= 0 or years > 30:
        raise ValueError("analysis_years must be an integer from 1 to 30.")
    discount_rate = num(data, "discount_rate", -0.999999)
    tasks = num(data, "tasks_per_month", 0)
    hours_per_task = num(data, "hours_per_task", 0)
    time_saved = num(data, "time_saved_pct", 0, 1)
    adoption = num(data, "adoption_rate", 0, 1)
    hourly_cost = num(data, "loaded_hourly_cost", 0)
    realization = num(data, "cash_realization_pct", 0, 1)
    adoption_sensitivity = data.get("adoption_sensitivity")
    if not isinstance(adoption_sensitivity, list) or not adoption_sensitivity:
        raise ValueError("adoption_sensitivity must be a non-empty array.")
    if any(isinstance(item, bool) or not isinstance(item, (int, float)) or not math.isfinite(item) or item < 0 or item > 1 for item in adoption_sensitivity):
        raise ValueError("Every adoption sensitivity value must be between 0 and 1.")

    input_tokens_month = requests * input_tokens
    output_tokens_month = requests * output_tokens
    inference_monthly = (
        input_tokens_month * input_price + output_tokens_month * output_price
    ) / 1_000_000
    cloud_monthly = cloud_fixed + cloud_variable
    recurring_annual = 12 * (inference_monthly + cloud_monthly) + support
    capacity_hours_annual = tasks * hours_per_task * time_saved * adoption * 12
    gross_productivity_value = capacity_hours_annual * hourly_cost
    realized_annual_benefit = gross_productivity_value * realization
    annual_net_benefit = realized_annual_benefit - recurring_annual
    cash_flows = np.array([annual_net_benefit] * years, dtype=float)
    npv = float(-implementation + np.sum(cash_flows / np.power(1 + discount_rate, np.arange(1, years + 1))))
    total_benefit = realized_annual_benefit * years
    total_cost = recurring_annual * years + implementation
    roi = (total_benefit - total_cost) / total_cost if total_cost > 0 else None
    monthly_net_benefit = annual_net_benefit / 12
    payback_months = implementation / monthly_net_benefit if implementation and monthly_net_benefit > 0 else 0.0 if implementation == 0 else None
    breakeven_denominator = tasks * hours_per_task * time_saved * 12 * hourly_cost * realization
    breakeven_adoption = recurring_annual / breakeven_denominator if breakeven_denominator > 0 else None
    annual_schedule = []
    for year in range(1, years + 1):
        annual_schedule.append({
            "year": year,
            "realized_productivity_benefit": realized_annual_benefit,
            "recurring_tco": recurring_annual,
            "implementation_cost": implementation if year == 1 else 0.0,
            "net_cash_flow": annual_net_benefit - (implementation if year == 1 else 0.0),
        })
    sensitivity = []
    for scenario_adoption in adoption_sensitivity:
        benefit = tasks * hours_per_task * time_saved * float(scenario_adoption) * 12 * hourly_cost * realization
        scenario_total_benefit = benefit * years
        sensitivity.append({
            "adoption_rate": float(scenario_adoption),
            "annual_realized_benefit": benefit,
            "annual_net_benefit": benefit - recurring_annual,
            "horizon_roi": (scenario_total_benefit - total_cost) / total_cost if total_cost else None,
        })
    return {
        "currency": currency,
        "token_cost": {
            "monthly_input_tokens": input_tokens_month,
            "monthly_output_tokens": output_tokens_month,
            "monthly_inference_cost": inference_monthly,
            "annual_inference_cost": inference_monthly * 12,
        },
        "cloud_cost": {
            "monthly_fixed": cloud_fixed,
            "monthly_variable": cloud_variable,
            "annual_support": support,
            "annual_recurring_tco": recurring_annual,
            "implementation_cost": implementation,
        },
        "productivity_value": {
            "annual_capacity_hours_released": capacity_hours_annual,
            "gross_productivity_value": gross_productivity_value,
            "cash_realization_pct": realization,
            "annual_cashable_benefit": realized_annual_benefit,
        },
        "business_case": {
            "analysis_years": years,
            "annual_net_benefit_after_recurring_tco": annual_net_benefit,
            "npv": npv,
            "horizon_roi": roi,
            "payback_months": payback_months,
            "break_even_adoption_rate": breakeven_adoption,
            "annual_schedule": annual_schedule,
            "adoption_sensitivity": sensitivity,
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="Path to JSON GenAI business-case inputs.")
    args = parser.parse_args()
    try:
        result = calculate(json.loads(args.input.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError, TypeError, ValueError, OverflowError) as error:
        print(f"Input/calculation error: {error}", file=sys.stderr)
        return 2
    case = result["business_case"]
    print(json.dumps(result, indent=2, allow_nan=False))
    print(f"\nExecutive summary — {result['currency']} | {case['analysis_years']}-year case")
    print(f"Annual TCO: {result['cloud_cost']['annual_recurring_tco']:,.2f} | Annual cashable benefit: {result['productivity_value']['annual_cashable_benefit']:,.2f}")
    roi_text = "n/a" if case["horizon_roi"] is None else f"{case['horizon_roi']:.1%}"
    payback_text = "n/a" if case["payback_months"] is None else f"{case['payback_months']:.1f} months"
    print(f"NPV: {case['npv']:,.2f} | ROI: {roi_text} | Payback: {payback_text}")
    print("\nCost build")
    print("| Cost item | Monthly | Annual |")
    print("|---|---:|---:|")
    print(f"| Inference | {result['token_cost']['monthly_inference_cost']:,.2f} | {result['token_cost']['annual_inference_cost']:,.2f} |")
    print(f"| Cloud compute/platform | {result['cloud_cost']['monthly_fixed'] + result['cloud_cost']['monthly_variable']:,.2f} | {(result['cloud_cost']['monthly_fixed'] + result['cloud_cost']['monthly_variable']) * 12:,.2f} |")
    print(f"| Support | — | {result['cloud_cost']['annual_support']:,.2f} |")
    print("\n| Year | Cashable benefit | Recurring TCO | Implementation | Net cash flow |")
    print("|---:|---:|---:|---:|---:|")
    for row in case["annual_schedule"]:
        print(f"| {row['year']} | {row['realized_productivity_benefit']:,.2f} | {row['recurring_tco']:,.2f} | {row['implementation_cost']:,.2f} | {row['net_cash_flow']:,.2f} |")
    print("\n| Adoption | Annual cashable benefit | Annual net benefit | Horizon ROI |")
    print("|---:|---:|---:|---:|")
    for row in case["adoption_sensitivity"]:
        roi = "n/a" if row["horizon_roi"] is None else f"{row['horizon_roi']:.1%}"
        print(f"| {row['adoption_rate']:.1%} | {row['annual_realized_benefit']:,.2f} | {row['annual_net_benefit']:,.2f} | {roi} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

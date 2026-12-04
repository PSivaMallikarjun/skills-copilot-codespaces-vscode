#!/usr/bin/env python3
"""Run seeded GBM paths and probabilistic cash-flow NPV simulations."""

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np


def finite(value, name, minimum=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be finite.")
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} must be at least {minimum}.")
    return float(value)


def calculate(data):
    if not isinstance(data, dict):
        raise ValueError("Input must be a JSON object.")
    currency = data.get("currency")
    if not isinstance(currency, str) or not currency.strip():
        raise ValueError("currency must be a non-empty unit label.")
    initial = finite(data.get("initial_value"), "initial_value", 0)
    if initial == 0:
        raise ValueError("initial_value must be positive.")
    drift = finite(data.get("annual_drift"), "annual_drift")
    volatility = finite(data.get("annual_volatility"), "annual_volatility", 0)
    years_value = finite(data.get("years"), "years", 1)
    if not years_value.is_integer():
        raise ValueError("years must be an integer.")
    years = int(years_value)
    steps_per_year = data.get("steps_per_year", 12)
    trials = data.get("trials", 10000)
    seed = data.get("seed", 42)
    if isinstance(steps_per_year, bool) or not isinstance(steps_per_year, int) or not 1 <= steps_per_year <= 252:
        raise ValueError("steps_per_year must be an integer from 1 to 252.")
    if isinstance(trials, bool) or not isinstance(trials, int) or not 10000 <= trials <= 1000000:
        raise ValueError("trials must be an integer from 10000 to 1000000.")
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise ValueError("seed must be a non-negative integer.")
    discount = finite(data.get("discount_rate"), "discount_rate")
    if discount <= -1:
        raise ValueError("discount_rate must be greater than -100%.")
    raw_flows = data.get("annual_cash_flows")
    if not isinstance(raw_flows, list) or len(raw_flows) != years:
        raise ValueError("annual_cash_flows must contain one entry per forecast year.")
    if years * steps_per_year > 5000 or trials * years * steps_per_year > 5000000:
        raise ValueError("Simulation exceeds the supported path-size limit (5 million trial-steps).")
    means, standard_deviations = [], []
    for index, flow in enumerate(raw_flows):
        if not isinstance(flow, dict):
            raise ValueError(f"annual_cash_flows[{index}] must be an object.")
        means.append(finite(flow.get("mean"), f"annual_cash_flows[{index}].mean"))
        standard_deviations.append(finite(flow.get("standard_deviation"), f"annual_cash_flows[{index}].standard_deviation", 0))

    rng = np.random.default_rng(seed)
    step_count = years * steps_per_year
    dt = 1.0 / steps_per_year
    shocks = rng.standard_normal((trials, step_count))
    increments = np.exp((drift - 0.5 * volatility**2) * dt + volatility * math.sqrt(dt) * shocks)
    paths = initial * np.cumprod(increments, axis=1)
    yearly_paths = paths[:, steps_per_year - 1::steps_per_year]
    gbm_rows = []
    for year in range(years):
        values = yearly_paths[:, year]
        gbm_rows.append({
            "year": year + 1,
            "p10": float(np.percentile(values, 10)),
            "p50": float(np.percentile(values, 50)),
            "p90": float(np.percentile(values, 90)),
            "probability_below_initial": float(np.mean(values < initial)),
        })
    simulated_flows = rng.normal(np.asarray(means), np.asarray(standard_deviations), size=(trials, years))
    discount_periods = np.arange(1, years + 1)
    npvs = np.sum(simulated_flows / np.power(1 + discount, discount_periods), axis=1)
    cashflow_summary = {
        "npv_mean": float(np.mean(npvs)),
        "npv_p10": float(np.percentile(npvs, 10)),
        "npv_p50": float(np.percentile(npvs, 50)),
        "npv_p90": float(np.percentile(npvs, 90)),
        "probability_npv_negative": float(np.mean(npvs < 0)),
    }
    return {
        "currency": currency,
        "trials": trials,
        "seed": seed,
        "gbm_terminal_value": gbm_rows[-1],
        "gbm_percentiles_by_year": gbm_rows,
        "cashflow_npv": cashflow_summary,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="Path to JSON assumptions.")
    args = parser.parse_args()
    try:
        result = calculate(json.loads(args.input.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError, TypeError, ValueError, OverflowError, FloatingPointError) as error:
        print(f"Input/calculation error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    terminal = result["gbm_terminal_value"]
    cash = result["cashflow_npv"]
    print(f"\nExecutive summary — {result['trials']:,} trials | Terminal P10/P50/P90: {terminal['p10']:,.2f} / {terminal['p50']:,.2f} / {terminal['p90']:,.2f} {result['currency']}")
    print(f"Cash-flow NPV P10/P50/P90: {cash['npv_p10']:,.2f} / {cash['npv_p50']:,.2f} / {cash['npv_p90']:,.2f} | P(NPV < 0): {cash['probability_npv_negative']:.2%}")
    print("\n| Year | P10 | P50 | P90 | P(value below initial) |")
    print("|---:|---:|---:|---:|---:|")
    for row in result["gbm_percentiles_by_year"]:
        print(f"| {row['year']} | {row['p10']:,.2f} | {row['p50']:,.2f} | {row['p90']:,.2f} | {row['probability_below_initial']:.2%} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

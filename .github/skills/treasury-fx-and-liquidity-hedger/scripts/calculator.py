#!/usr/bin/env python3
"""13-week INR liquidity forecast with USD/INR hedges and swap settlements."""

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np


def num(obj, key, low=None, high=None):
    value = obj.get(key)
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
    opening_cash = num(data, "opening_cash_inr_crores")
    minimum_cash = num(data, "minimum_cash_inr_crores", 0)
    shock = num(data, "fx_shock_pct", -0.99)
    weekly = data.get("weekly_flows")
    if not isinstance(weekly, list) or len(weekly) != 13:
        raise ValueError("weekly_flows must contain exactly 13 weeks.")
    swaps = data.get("swaps", [])
    if not isinstance(swaps, list):
        raise ValueError("swaps must be an array.")

    swap_by_week = np.zeros(13)
    swap_schedule = []
    for swap in swaps:
        if not isinstance(swap, dict) or not isinstance(swap.get("name"), str):
            raise ValueError("Each swap requires a name and terms.")
        notional = num(swap, "notional_inr_crores", 0)
        direction = swap.get("direction")
        if direction not in {"pay_fixed", "receive_fixed"}:
            raise ValueError(f"{swap['name']}: direction must be pay_fixed or receive_fixed.")
        fixed = num(swap, "fixed_rate", 0, 1)
        floating = num(swap, "floating_rate", 0, 1)
        accrual = num(swap, "period_fraction", 0)
        settlement_week = num(swap, "settlement_week", 1, 13)
        if not settlement_week.is_integer():
            raise ValueError(f"{swap['name']}: settlement_week must be an integer.")
        net_rate = floating - fixed if direction == "pay_fixed" else fixed - floating
        settlement = net_rate * notional * accrual
        swap_by_week[int(settlement_week) - 1] += settlement
        swap_schedule.append({
            "name": swap["name"],
            "notional_inr_crores": notional,
            "direction": direction,
            "net_settlement_inr_crores": settlement,
            "settlement_week": int(settlement_week),
        })

    base_rows = []
    stress_rows = []
    exposure_summary = []
    base_cash = opening_cash
    stress_cash = opening_cash
    for index, flow in enumerate(weekly, start=1):
        if not isinstance(flow, dict) or flow.get("week") != index:
            raise ValueError("weekly_flows must be numbered consecutively from week 1 to 13.")
        inflows = num(flow, "inflows_inr_crores", 0)
        outflows = num(flow, "outflows_inr_crores", 0)
        exposure = num(flow, "net_usd_exposure_usd_millions")
        spot = num(flow, "spot_usd_inr", 0.000001)
        forward = num(flow, "forward_usd_inr", 0.000001)
        hedge_ratio = num(flow, "hedge_ratio", 0, 1)
        hedged_usd = exposure * hedge_ratio
        unhedged_usd = exposure - hedged_usd
        base_fx_cash = (hedged_usd * forward + unhedged_usd * spot) / 10
        stress_fx_cash = (hedged_usd * forward + unhedged_usd * spot * (1 + shock)) / 10
        swap_cash = float(swap_by_week[index - 1])
        base_change = inflows - outflows + base_fx_cash + swap_cash
        stress_change = inflows - outflows + stress_fx_cash + swap_cash
        opening_base = base_cash
        opening_stress = stress_cash
        base_cash += base_change
        stress_cash += stress_change
        base_rows.append({
            "week": index,
            "opening_cash": opening_base,
            "inflows": inflows,
            "outflows": outflows,
            "net_usd_exposure_usd_millions": exposure,
            "hedged_usd_usd_millions": hedged_usd,
            "unhedged_usd_usd_millions": unhedged_usd,
            "fx_cash_inr_crores": base_fx_cash,
            "swap_settlement_inr_crores": swap_cash,
            "ending_cash": base_cash,
            "headroom_to_minimum": base_cash - minimum_cash,
            "minimum_cash_breach": base_cash < minimum_cash,
        })
        stress_rows.append({
            "week": index,
            "opening_cash": opening_stress,
            "fx_stress_cash_inr_crores": stress_fx_cash,
            "ending_cash": stress_cash,
            "headroom_to_minimum": stress_cash - minimum_cash,
            "minimum_cash_breach": stress_cash < minimum_cash,
        })
        exposure_summary.append(abs(hedged_usd))

    return {
        "currency": currency,
        "fx_shock_pct": shock,
        "minimum_cash_inr_crores": minimum_cash,
        "base_case": {
            "lowest_cash": min(row["ending_cash"] for row in base_rows),
            "lowest_cash_week": min(base_rows, key=lambda row: row["ending_cash"])["week"],
            "breach_weeks": [row["week"] for row in base_rows if row["minimum_cash_breach"]],
            "hedged_usd_notional_millions": float(np.sum(exposure_summary)),
            "weekly_forecast": base_rows,
        },
        "fx_stress_case": {
            "lowest_cash": min(row["ending_cash"] for row in stress_rows),
            "lowest_cash_week": min(stress_rows, key=lambda row: row["ending_cash"])["week"],
            "breach_weeks": [row["week"] for row in stress_rows if row["minimum_cash_breach"]],
            "weekly_forecast": stress_rows,
        },
        "swaps": swap_schedule,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="Path to JSON treasury assumptions.")
    args = parser.parse_args()
    try:
        result = calculate(json.loads(args.input.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError, TypeError, ValueError, OverflowError) as error:
        print(f"Input/calculation error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    print(f"\nExecutive summary — {result['currency']} | 13-week minimum cash: {result['minimum_cash_inr_crores']:,.2f}")
    print(f"Base low cash: {result['base_case']['lowest_cash']:,.2f} (week {result['base_case']['lowest_cash_week']}) | Breaches: {result['base_case']['breach_weeks']}")
    print(f"FX-stress low cash: {result['fx_stress_case']['lowest_cash']:,.2f} (week {result['fx_stress_case']['lowest_cash_week']}) | Breaches: {result['fx_stress_case']['breach_weeks']}")
    print("\n| Week | INR inflows | INR outflows | USD exposure ($m) | Hedged ($m) | FX cash (INR cr) | Swap (INR cr) | Ending cash | Headroom |")
    print("|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for row in result["base_case"]["weekly_forecast"]:
        print(f"| {row['week']} | {row['inflows']:,.2f} | {row['outflows']:,.2f} | {row['net_usd_exposure_usd_millions']:,.3f} | {row['hedged_usd_usd_millions']:,.3f} | {row['fx_cash_inr_crores']:,.2f} | {row['swap_settlement_inr_crores']:,.2f} | {row['ending_cash']:,.2f} | {row['headroom_to_minimum']:,.2f} |")
    print("\n| Week | FX-stress ending cash | Headroom | Breach |")
    print("|---:|---:|---:|---|")
    for row in result["fx_stress_case"]["weekly_forecast"]:
        print(f"| {row['week']} | {row['ending_cash']:,.2f} | {row['headroom_to_minimum']:,.2f} | {'YES' if row['minimum_cash_breach'] else 'No'} |")
    print("\n| Swap | Direction | Notional (INR cr) | Net settlement (INR cr) | Week |")
    print("|---|---|---:|---:|---:|")
    for row in result["swaps"]:
        print(f"| {row['name']} | {row['direction']} | {row['notional_inr_crores']:,.2f} | {row['net_settlement_inr_crores']:+,.2f} | {row['settlement_week']} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

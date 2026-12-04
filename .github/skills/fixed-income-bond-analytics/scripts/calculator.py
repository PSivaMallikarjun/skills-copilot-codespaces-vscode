#!/usr/bin/env python3
"""Calculate bond yields, duration, convexity, and yield-shock price impacts."""

import argparse
import json
import math
import sys
from pathlib import Path


def finite(data, key, *, minimum=None, strict=False):
    value = data.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{key} must be finite.")
    if minimum is not None and (value <= minimum if strict else value < minimum):
        raise ValueError(f"{key} must be {'greater than' if strict else 'at least'} {minimum}.")
    return float(value)


def cashflows(par, coupon_rate, years, frequency):
    periods_exact = years * frequency
    periods = round(periods_exact)
    if abs(periods_exact - periods) > 1e-8 or periods < 1:
        raise ValueError("Maturity must be a positive whole number of coupon periods.")
    coupon = par * coupon_rate / frequency
    flows = [coupon] * periods
    flows[-1] += par
    return flows


def bond_price(flows, yield_rate, frequency):
    periodic_rate = yield_rate / frequency
    if periodic_rate <= -1:
        raise ValueError("Yield must be greater than negative coupon frequency.")
    return sum(amount / (1 + periodic_rate) ** period for period, amount in enumerate(flows, start=1))


def solve_yield(flows, price, frequency):
    lower = -frequency + 1e-10
    upper = 1.0
    low_price = bond_price(flows, upper, frequency)
    while low_price > price and upper < 1e8:
        upper = upper * 2 + 1
        low_price = bond_price(flows, upper, frequency)
    high_price = bond_price(flows, lower, frequency)
    if price > high_price * (1 + 1e-10) or price < low_price * (1 - 1e-10):
        raise ValueError("Market price is outside the finite yield-solver range.")
    for _ in range(200):
        middle = (lower + upper) / 2
        value = bond_price(flows, middle, frequency)
        if abs(value - price) <= 1e-11 * max(1.0, price):
            return middle
        if value > price:
            lower = middle
        else:
            upper = middle
    return (lower + upper) / 2


def analytics(flows, yield_rate, frequency):
    price = bond_price(flows, yield_rate, frequency)
    periodic_rate = yield_rate / frequency
    macaulay = modified = convexity = 0.0
    for period, amount in enumerate(flows, start=1):
        pv = amount / (1 + periodic_rate) ** period
        macaulay += (period / frequency) * pv / price
        convexity += pv * period * (period + 1) / (frequency**2 * price * (1 + periodic_rate) ** 2)
    modified = macaulay / (1 + periodic_rate)
    return price, macaulay, modified, convexity


def calculate(data):
    if not isinstance(data, dict):
        raise ValueError("Input must be a JSON object.")
    currency = data.get("currency")
    if not isinstance(currency, str) or not currency.strip():
        raise ValueError("currency must be a non-empty unit label.")
    par = finite(data, "face_value", minimum=0, strict=True)
    coupon_rate = finite(data, "annual_coupon_rate", minimum=0)
    years = finite(data, "years_to_maturity", minimum=0, strict=True)
    market_price = finite(data, "market_price", minimum=0, strict=True)
    frequency = data.get("coupon_frequency")
    if isinstance(frequency, bool) or not isinstance(frequency, int) or frequency not in {1, 2, 4, 12}:
        raise ValueError("coupon_frequency must be one of 1, 2, 4, or 12.")
    shocks = data.get("yield_shocks_bps")
    if not isinstance(shocks, list) or not shocks:
        raise ValueError("yield_shocks_bps must be a non-empty array.")
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in shocks):
        raise ValueError("Yield shocks must be finite basis-point values.")
    flows = cashflows(par, coupon_rate, years, frequency)
    ytm = solve_yield(flows, market_price, frequency)
    model_price, macaulay, modified, convexity = analytics(flows, ytm, frequency)
    ytc = None
    if data.get("call_price") is not None or data.get("years_to_call") is not None:
        call_price = finite(data, "call_price", minimum=0, strict=True)
        call_years = finite(data, "years_to_call", minimum=0, strict=True)
        call_flows = cashflows(par, coupon_rate, call_years, frequency)
        call_flows[-1] = call_flows[-1] - par + call_price
        ytc = solve_yield(call_flows, market_price, frequency)
    shock_rows = []
    for shock in shocks:
        shocked_yield = ytm + float(shock) / 10000.0
        if shocked_yield <= -frequency:
            raise ValueError("A yield shock moves yield below the pricing boundary.")
        shocked_price = bond_price(flows, shocked_yield, frequency)
        change = shocked_price - model_price
        yield_change = float(shock) / 10000.0
        approximate_change_pct = -modified * yield_change + 0.5 * convexity * yield_change**2
        shock_rows.append({
            "yield_shock_bps": float(shock),
            "shocked_yield": shocked_yield,
            "shocked_price": shocked_price,
            "exact_price_change_pct": change / model_price,
            "duration_convexity_estimate_pct": approximate_change_pct,
        })
    return {
        "currency": currency,
        "market_price": market_price,
        "model_price_at_ytm": model_price,
        "yield_to_maturity": ytm,
        "yield_to_call": ytc,
        "macaulay_duration_years": macaulay,
        "modified_duration_years": modified,
        "convexity": convexity,
        "cashflow_periods": len(flows),
        "yield_shocks": shock_rows,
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
    ytc = "n/a" if result["yield_to_call"] is None else f"{result['yield_to_call']:.2%}"
    print(f"\nExecutive summary — YTM: {result['yield_to_maturity']:.2%} | YTC: {ytc} | Modified duration: {result['modified_duration_years']:.3f} | Convexity: {result['convexity']:.3f}")
    print("\n| Shock (bps) | Exact shocked price | Exact change | Duration + convexity estimate |")
    print("|---:|---:|---:|---:|")
    for row in result["yield_shocks"]:
        print(f"| {row['yield_shock_bps']:,.0f} | {row['shocked_price']:,.2f} | {row['exact_price_change_pct']:.2%} | {row['duration_convexity_estimate_pct']:.2%} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

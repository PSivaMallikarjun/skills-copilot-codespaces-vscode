#!/usr/bin/env python3
"""Product-level price-volume-mix-FX revenue bridge and factual commentary."""

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np


def finite_number(obj, key, low=None, strict_low=False):
    value = obj.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{key} must be a finite number.")
    value = float(value)
    if low is not None and (value <= low if strict_low else value < low):
        operator = "greater than" if strict_low else "at least"
        raise ValueError(f"{key} must be {operator} {low}.")
    return value


def calculate(data):
    if not isinstance(data, dict) or not isinstance(data.get("products"), list) or not data["products"]:
        raise ValueError("Input must contain a non-empty products array.")
    currency = data.get("currency")
    if not isinstance(currency, str) or not currency.strip():
        raise ValueError("currency must be a non-empty unit label.")
    budget_ebitda = finite_number(data, "budget_ebitda")
    actual_ebitda = finite_number(data, "actual_ebitda")

    products = []
    seen = set()
    for item in data["products"]:
        if not isinstance(item, dict) or not isinstance(item.get("name"), str) or not item["name"].strip():
            raise ValueError("Each product needs a non-empty name.")
        name = item["name"].strip()
        if name in seen:
            raise ValueError(f"Duplicate product name: {name}.")
        seen.add(name)
        products.append({
            "name": name,
            "budget_volume": finite_number(item, "budget_volume", 0),
            "actual_volume": finite_number(item, "actual_volume", 0),
            "budget_price": finite_number(item, "budget_price", 0),
            "actual_price": finite_number(item, "actual_price", 0),
            "budget_fx": finite_number(item, "budget_fx", 0, True),
            "actual_fx": finite_number(item, "actual_fx", 0, True),
        })
    budget_volume = float(np.sum([item["budget_volume"] for item in products]))
    if budget_volume <= 0:
        raise ValueError("Total budget volume must be positive for the volume/mix bridge.")
    actual_volume = float(np.sum([item["actual_volume"] for item in products]))
    budget_revenue = float(np.sum([item["budget_volume"] * item["budget_price"] * item["budget_fx"] for item in products]))
    actual_revenue = float(np.sum([item["actual_volume"] * item["actual_price"] * item["actual_fx"] for item in products]))
    base_rate_actual_revenue = float(np.sum([item["actual_volume"] * item["budget_price"] * item["budget_fx"] for item in products]))
    weighted_budget_unit_value = budget_revenue / budget_volume
    volume_variance = (actual_volume - budget_volume) * weighted_budget_unit_value
    mix_variance = base_rate_actual_revenue - budget_revenue - volume_variance
    price_variance = sum(
        item["actual_volume"] * (item["actual_price"] - item["budget_price"]) * item["budget_fx"]
        for item in products
    )
    fx_variance = sum(
        item["actual_volume"] * item["actual_price"] * (item["actual_fx"] - item["budget_fx"])
        for item in products
    )
    total_variance = actual_revenue - budget_revenue
    bridge_total = price_variance + volume_variance + mix_variance + fx_variance
    reconciliation = total_variance - bridge_total
    if not math.isclose(reconciliation, 0, abs_tol=1e-8 * max(1, abs(total_variance))):
        raise ValueError(f"PVM/FX bridge does not reconcile; residual is {reconciliation}.")
    pct_variance = total_variance / budget_revenue if budget_revenue else None

    components = [
        ("price", price_variance),
        ("volume", volume_variance),
        ("mix", mix_variance),
        ("FX", fx_variance),
    ]
    drivers = ", ".join(
        f"{name} {value:+,.2f} {'favorable' if value >= 0 else 'unfavorable'}"
        for name, value in sorted(components, key=lambda item: abs(item[1]), reverse=True)
    )
    pct_text = "percentage unavailable (zero budget revenue)" if pct_variance is None else f"{pct_variance:+.1%}"
    narrative = (
        f"Revenue was {actual_revenue:,.2f} {currency}, {total_variance:+,.2f} "
        f"({pct_text}) versus budget. The measured bridge is {drivers}. "
        f"EBITDA was {actual_ebitda:,.2f} versus {budget_ebitda:,.2f}, "
        f"a variance of {actual_ebitda - budget_ebitda:+,.2f}. "
        "The bridge quantifies outcomes and does not establish their business causes."
    )
    return {
        "currency": currency,
        "budget_revenue": budget_revenue,
        "actual_revenue": actual_revenue,
        "revenue_variance": total_variance,
        "revenue_variance_pct": pct_variance,
        "components": {
            "price": price_variance,
            "volume": volume_variance,
            "mix": mix_variance,
            "fx": fx_variance,
            "total": bridge_total,
            "reconciliation_difference": reconciliation,
        },
        "budget_ebitda": budget_ebitda,
        "actual_ebitda": actual_ebitda,
        "ebitda_variance": actual_ebitda - budget_ebitda,
        "products": products,
        "commentary": narrative,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="Path to JSON budget and actuals.")
    args = parser.parse_args()
    try:
        result = calculate(json.loads(args.input.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError, TypeError, ValueError, OverflowError) as error:
        print(f"Input/calculation error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    print(f"\nExecutive summary — {result['currency']}")
    variance_pct = "n/a" if result["revenue_variance_pct"] is None else f"{result['revenue_variance_pct']:+.1%}"
    print(f"Revenue: budget {result['budget_revenue']:,.2f} | actual {result['actual_revenue']:,.2f} | variance {result['revenue_variance']:+,.2f} ({variance_pct})")
    print("| Revenue bridge | Variance |")
    print("|---|---:|")
    for key in ("price", "volume", "mix", "fx", "total", "reconciliation_difference"):
        print(f"| {key.replace('_', ' ').title()} | {result['components'][key]:+,.2f} |")
    print(f"\nBoard commentary: {result['commentary']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

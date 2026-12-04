#!/usr/bin/env python3
"""Peer-multiple quartiles and implied enterprise/equity values."""

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np


FIELDS = ("enterprise_value", "market_cap", "net_debt", "revenue", "ebitda", "net_income", "book_equity")
MULTIPLES = {
    "EV/EBITDA": ("enterprise_value", "ebitda", "enterprise"),
    "EV/Sales": ("enterprise_value", "revenue", "enterprise"),
    "P/E": ("market_cap", "net_income", "equity"),
    "P/B": ("market_cap", "book_equity", "equity"),
}


def record_number(record, key):
    value = record.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{record.get('name', 'Record')}: {key} must be finite numeric data.")
    return float(value)


def calculate(data):
    if not isinstance(data, dict) or not isinstance(data.get("target"), dict):
        raise ValueError("Input must include a target object and peers array.")
    if not isinstance(data.get("peers"), list) or len(data["peers"]) < 2:
        raise ValueError("At least two peer records are required.")
    currency = data.get("currency")
    if not isinstance(currency, str) or not currency.strip():
        raise ValueError("currency must be a non-empty unit label.")

    target = data["target"]
    peers = data["peers"]
    if not isinstance(target.get("name"), str):
        raise ValueError("target.name is required.")
    record_number(target, "net_debt")
    for field in FIELDS:
        record_number(target, field)
    for peer in peers:
        if not isinstance(peer, dict) or not isinstance(peer.get("name"), str):
            raise ValueError("Every peer must have a name and numeric financial fields.")
        for field in FIELDS:
            record_number(peer, field)

    results = {}
    for label, (numerator, denominator, value_type) in MULTIPLES.items():
        valid = []
        excluded = []
        for peer in peers:
            num = record_number(peer, numerator)
            den = record_number(peer, denominator)
            if num <= 0 or den <= 0:
                excluded.append({"name": peer["name"], "reason": f"non-positive {numerator if num <= 0 else denominator}"})
            else:
                valid.append((peer["name"], num / den))

        if len(valid) < 2:
            results[label] = {
                "peer_count": len(valid),
                "excluded": excluded,
                "status": "insufficient_comps",
                "quartiles": None,
                "implied_values": None,
            }
            continue

        quartiles = np.quantile(np.array([multiple for _, multiple in valid]), [0.25, 0.50, 0.75])
        target_metric = record_number(target, denominator)
        target_net_debt = record_number(target, "net_debt")
        if target_metric <= 0:
            implied = None
        else:
            raw_values = target_metric * quartiles
            if value_type == "enterprise":
                ev_values = raw_values
                equity_values = raw_values - target_net_debt
            else:
                equity_values = raw_values
                ev_values = raw_values + target_net_debt
            implied = {
                "enterprise_value": {"q1": float(ev_values[0]), "median": float(ev_values[1]), "q3": float(ev_values[2])},
                "equity_value": {"q1": float(equity_values[0]), "median": float(equity_values[1]), "q3": float(equity_values[2])},
            }

        quartile_values = {"q1": float(quartiles[0]), "median": float(quartiles[1]), "q3": float(quartiles[2])}
        results[label] = {
            "peer_count": len(valid),
            "excluded": excluded,
            "status": "ok" if implied is not None else "non_positive_target_metric",
            "quartiles": quartile_values,
            "implied_values": implied,
            "valid_peer_multiples": [{"name": name, "multiple": multiple} for name, multiple in valid],
        }
    return {"currency": currency, "target": target["name"], "multiples": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="Path to JSON peer data.")
    args = parser.parse_args()
    try:
        result = calculate(json.loads(args.input.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError, TypeError, ValueError) as error:
        print(f"Input/calculation error: {error}", file=sys.stderr)
        return 2

    print(json.dumps(result, indent=2, allow_nan=False))
    print(f"\nExecutive summary — {result['target']} | {result['currency']}")
    print("| Multiple | Peers | Q1 | Median | Q3 | EV low | EV median | EV high | Equity low | Equity median | Equity high |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for label, stats in result["multiples"].items():
        quartiles = stats["quartiles"] or {}
        implied = stats["implied_values"] or {}
        ev = implied.get("enterprise_value", {})
        equity = implied.get("equity_value", {})
        def fmt(value):
            return "n/a" if value is None else f"{value:,.2f}"
        print(
            f"| {label} | {stats['peer_count']} | {fmt(quartiles.get('q1'))} | "
            f"{fmt(quartiles.get('median'))} | {fmt(quartiles.get('q3'))} | "
            f"{fmt(ev.get('q1'))} | {fmt(ev.get('median'))} | {fmt(ev.get('q3'))} | "
            f"{fmt(equity.get('q1'))} | {fmt(equity.get('median'))} | {fmt(equity.get('q3'))} |"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

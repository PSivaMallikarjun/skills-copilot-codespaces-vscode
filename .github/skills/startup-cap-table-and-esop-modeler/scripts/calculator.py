#!/usr/bin/env python3
"""Round-by-round fully diluted cap table and simplified exit waterfall."""

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np


def num(obj, key, default=None, low=None, high=None):
    value = obj.get(key, default)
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
    founders = data.get("founders")
    rounds = data.get("rounds")
    if not isinstance(currency, str) or not currency.strip():
        raise ValueError("currency must be a non-empty unit label.")
    if not isinstance(founders, list) or not founders or not isinstance(rounds, list) or not rounds:
        raise ValueError("founders and rounds must be non-empty arrays.")

    holders = {}
    for founder in founders:
        if not isinstance(founder, dict) or not isinstance(founder.get("name"), str):
            raise ValueError("Every founder needs a name and shares.")
        name = founder["name"].strip()
        if not name or name in holders or name == "ESOP":
            raise ValueError(f"Founder name is empty, duplicated, or reserved: {name!r}.")
        holders[name] = {"type": "common", "shares": num(founder, "shares", low=0.000001)}
    holders["ESOP"] = {"type": "common", "shares": num(data, "existing_option_pool_shares", low=0)}

    round_classes = []
    round_schedule = []
    seen_rounds = set()
    for round_data in rounds:
        if not isinstance(round_data, dict) or not isinstance(round_data.get("name"), str):
            raise ValueError("Each financing round needs a name and terms.")
        name = round_data["name"].strip()
        if not name or name in seen_rounds or name in holders:
            raise ValueError(f"Financing round name is empty or duplicated: {name!r}.")
        seen_rounds.add(name)
        pre_money = num(round_data, "pre_money_valuation", low=0.000001)
        investment = num(round_data, "investment", low=0.000001)
        pool_target = num(round_data, "option_pool_target_pct", 0, 0, 0.99)
        pool_before = float(np.sum([holder["shares"] for holder in holders.values()]))
        existing_pool = holders["ESOP"]["shares"]
        pool_top_up = max(0.0, (pool_target * pool_before - existing_pool) / (1 - pool_target)) if pool_target else 0.0
        holders["ESOP"]["shares"] += pool_top_up
        pre_convertible_shares = pool_before + pool_top_up
        reference_price = pre_money / pre_convertible_shares

        convertibles = round_data.get("convertibles", [])
        if not isinstance(convertibles, list):
            raise ValueError(f"{name}.convertibles must be an array.")
        conversion_details = []
        convertible_shares = 0.0
        convertible_preference = 0.0
        for item in convertibles:
            if not isinstance(item, dict) or not isinstance(item.get("name"), str):
                raise ValueError(f"Every {name} convertible needs a name and terms.")
            instrument = item.get("instrument")
            if instrument not in {"SAFE", "CCD"}:
                raise ValueError(f"{item['name']}: instrument must be SAFE or CCD.")
            amount = num(item, "amount", low=0.000001)
            discount_pct = num(item, "discount_pct", low=0, high=99.999999)
            interest_rate = num(item, "interest_rate", 0, 0, 1)
            years = num(item, "years", 0, 0)
            conversion_amount = amount * (1 + interest_rate * years) if instrument == "CCD" else amount
            conversion_price = reference_price * (1 - discount_pct / 100)
            cap = item.get("valuation_cap")
            if cap is not None:
                if isinstance(cap, bool) or not isinstance(cap, (int, float)) or not math.isfinite(cap) or cap <= 0:
                    raise ValueError(f"{item['name']}: valuation_cap must be positive when supplied.")
                conversion_price = min(conversion_price, float(cap) / pre_convertible_shares)
            if conversion_price <= 0:
                raise ValueError(f"{item['name']}: conversion price must be positive.")
            shares = conversion_amount / conversion_price
            convertible_shares += shares
            convertible_preference += conversion_amount
            conversion_details.append({
                "name": item["name"],
                "instrument": instrument,
                "conversion_amount": conversion_amount,
                "conversion_price": conversion_price,
                "shares_issued": shares,
            })

        priced_round_shares = pre_money / (pre_convertible_shares + convertible_shares)
        investor_shares = investment / priced_round_shares
        round_shares = convertible_shares + investor_shares
        holders[name] = {"type": "preferred", "shares": round_shares}
        preference = convertible_preference + investment
        round_classes.append({"name": name, "shares": round_shares, "preference": preference})
        round_schedule.append({
            "name": name,
            "pre_money_valuation": pre_money,
            "investment": investment,
            "option_pool_top_up_shares": pool_top_up,
            "convertibles": conversion_details,
            "priced_round_share_price": priced_round_shares,
            "new_money_shares": investor_shares,
            "total_round_shares": round_shares,
            "post_money_fully_diluted_shares": float(np.sum([holder["shares"] for holder in holders.values()])),
        })

    total_shares = float(np.sum([holder["shares"] for holder in holders.values()]))
    cap_table = [
        {
            "holder": name,
            "class": holder["type"],
            "shares": holder["shares"],
            "ownership_pct": holder["shares"] / total_shares,
        }
        for name, holder in holders.items()
    ]
    exits = data.get("exit_values")
    if not isinstance(exits, list) or not exits:
        raise ValueError("exit_values must be a non-empty array.")
    exit_values = []
    for value in exits:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise ValueError("Every exit value must be finite and non-negative.")
        exit_values.append(float(value))

    common = {name: holder["shares"] for name, holder in holders.items() if holder["type"] == "common"}
    common_shares = float(np.sum(list(common.values())))
    preference_total = sum(item["preference"] for item in round_classes)
    waterfall = []
    for exit_value in exit_values:
        pref_paid = min(exit_value, preference_total)
        round_payouts = {
            item["name"]: pref_paid * item["preference"] / preference_total if preference_total else 0.0
            for item in round_classes
        }
        common_payout = max(0.0, exit_value - pref_paid)
        as_converted = {
            name: exit_value * holder["shares"] / total_shares
            for name, holder in holders.items()
        }
        waterfall.append({
            "exit_value": exit_value,
            "preference_only": {
                "round_payouts": round_payouts,
                "common_pool_payout": common_payout,
                "preferred_investor_payout": pref_paid,
                "total_preference_claims": preference_total,
            },
            "as_converted": {
                "holder_payouts": as_converted,
                "preferred_investor_payout": sum(as_converted[item["name"]] for item in round_classes),
                "common_pool_payout": exit_value * common_shares / total_shares,
            },
        })

    return {
        "currency": currency,
        "fully_diluted_shares": total_shares,
        "cap_table": cap_table,
        "round_schedule": round_schedule,
        "liquidation_scenarios": waterfall,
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
    print(f"\nExecutive summary — {result['currency']} | Fully diluted shares: {result['fully_diluted_shares']:,.4f}")
    print("| Holder | Class | Shares | Ownership |")
    print("|---|---|---:|---:|")
    for row in result["cap_table"]:
        print(f"| {row['holder']} | {row['class']} | {row['shares']:,.4f} | {row['ownership_pct']:.2%} |")
    print("\n| Round | Pre-money | Investment | Pool top-up shares | Convertible shares | Round price | New-money shares |")
    print("|---|---:|---:|---:|---:|---:|---:|")
    for row in result["round_schedule"]:
        converted_shares = sum(item["shares_issued"] for item in row["convertibles"])
        print(
            f"| {row['name']} | {row['pre_money_valuation']:,.2f} | {row['investment']:,.2f} | "
            f"{row['option_pool_top_up_shares']:,.4f} | {converted_shares:,.4f} | "
            f"{row['priced_round_share_price']:,.4f} | {row['new_money_shares']:,.4f} |"
        )
    print("\n| Exit value | Pref-only investor proceeds | Pref-only common | As-converted investor proceeds | As-converted common |")
    print("|---:|---:|---:|---:|---:|")
    for row in result["liquidation_scenarios"]:
        print(
            f"| {row['exit_value']:,.2f} | {row['preference_only']['preferred_investor_payout']:,.2f} | "
            f"{row['preference_only']['common_pool_payout']:,.2f} | "
            f"{row['as_converted']['preferred_investor_payout']:,.2f} | "
            f"{row['as_converted']['common_pool_payout']:,.2f} |"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

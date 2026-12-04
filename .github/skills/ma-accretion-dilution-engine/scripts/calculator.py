#!/usr/bin/env python3
"""M&A consideration, PPA, goodwill, and pro-forma EPS analysis."""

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
    buyer, target = data.get("buyer"), data.get("target")
    if not isinstance(buyer, dict) or not isinstance(target, dict):
        raise ValueError("buyer and target financial objects are required.")
    currency = data.get("currency")
    if not isinstance(currency, str) or not currency.strip():
        raise ValueError("currency must be a non-empty unit label.")

    buyer_income = num(buyer, "net_income")
    buyer_shares = num(buyer, "shares", 0.000001)
    buyer_price = num(buyer, "share_price", 0.000001)
    cash_available = num(buyer, "cash_available", 0)
    cash_yield = num(buyer, "cash_yield", 0, 1)
    target_income = num(target, "net_income")
    target_shares = num(target, "shares", 0.000001)
    target_price = num(target, "share_price", 0.000001)
    target_debt = num(target, "debt", 0)
    target_cash = num(target, "cash", 0)
    target_book = num(target, "book_equity")
    premium = num(data, "premium_pct", 0)
    cash_pct = num(data, "cash_pct", 0, 1)
    stock_pct = num(data, "stock_pct", 0, 1)
    if not math.isclose(cash_pct + stock_pct, 1, abs_tol=1e-8):
        raise ValueError("cash_pct and stock_pct must sum to 1.")
    debt_rate = num(data, "debt_interest_rate", 0, 1)
    tax = num(data, "tax_rate", 0, 1)
    fees = num(data, "transaction_fees", 0)
    ppe_step_up = num(data, "ppe_step_up", 0)
    ppe_life = num(data, "ppe_useful_life", 0.000001)
    intangibles = num(data, "identifiable_intangibles", 0)
    intangible_life = num(data, "intangible_useful_life", 0.000001)
    synergies = num(data, "synergies", 0)
    realization = np.array([
        num(data, "year1_synergy_realization_pct", 0, 1),
        num(data, "year2_synergy_realization_pct", 0, 1),
    ])

    purchase_equity = target_shares * target_price * (1 + premium)
    cash_consideration = purchase_equity * cash_pct
    stock_consideration = purchase_equity * stock_pct
    cash_used = min(cash_available, cash_consideration)
    new_debt = cash_consideration - cash_used
    new_shares = stock_consideration / buyer_price
    assumed_net_debt = target_debt - target_cash
    purchase_enterprise_value = purchase_equity + assumed_net_debt

    deferred_tax_liability = (ppe_step_up + intangibles) * tax
    fair_value_net_assets = target_book + ppe_step_up + intangibles - deferred_tax_liability
    goodwill = purchase_enterprise_value - fair_value_net_assets
    incremental_d_and_a = ppe_step_up / ppe_life + intangibles / intangible_life
    standalone_eps = buyer_income / buyer_shares
    pro_forma_shares = buyer_shares + new_shares
    eps_results = []
    for year, realized_pct in enumerate(realization, start=1):
        realized_synergy = synergies * realized_pct
        debt_interest = new_debt * debt_rate
        foregone_interest = cash_used * cash_yield
        one_time_fees = fees if year == 1 else 0
        after_tax_adjustments = (
            realized_synergy - incremental_d_and_a - one_time_fees
        ) * (1 - tax) - (debt_interest + foregone_interest) * (1 - tax)
        pro_forma_income = buyer_income + target_income + after_tax_adjustments
        pro_forma_eps = pro_forma_income / pro_forma_shares
        accretion = pro_forma_eps / standalone_eps - 1 if standalone_eps else None
        eps_results.append({
            "year": year,
            "realized_synergies": realized_synergy,
            "incremental_d_and_a": incremental_d_and_a,
            "new_debt_interest": debt_interest,
            "foregone_cash_interest": foregone_interest,
            "one_time_fees": one_time_fees,
            "pro_forma_net_income": pro_forma_income,
            "pro_forma_shares": pro_forma_shares,
            "pro_forma_eps": pro_forma_eps,
            "standalone_buyer_eps": standalone_eps,
            "eps_accretion_pct": accretion,
        })

    return {
        "currency": currency,
        "purchase": {
            "equity_consideration": purchase_equity,
            "cash_consideration": cash_consideration,
            "cash_used": cash_used,
            "new_acquisition_debt": new_debt,
            "stock_consideration": stock_consideration,
            "new_buyer_shares": new_shares,
            "assumed_target_net_debt": assumed_net_debt,
            "purchase_enterprise_value": purchase_enterprise_value,
        },
        "purchase_price_allocation": {
            "target_book_equity": target_book,
            "ppe_step_up": ppe_step_up,
            "identifiable_intangibles": intangibles,
            "deferred_tax_liability": deferred_tax_liability,
            "fair_value_net_identifiable_assets": fair_value_net_assets,
            "goodwill": goodwill,
            "annual_incremental_d_and_a": incremental_d_and_a,
        },
        "eps_analysis": eps_results,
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
    print(f"\nExecutive summary — {result['currency']}")
    print(f"Purchase EV: {result['purchase']['purchase_enterprise_value']:,.2f} | Goodwill: {result['purchase_price_allocation']['goodwill']:,.2f}")
    print("\nSources and uses / consideration")
    print("| Item | Amount |")
    print("|---|---:|")
    for label, key in (
        ("Equity consideration", "equity_consideration"),
        ("Cash consideration", "cash_consideration"),
        ("Buyer cash used", "cash_used"),
        ("New acquisition debt", "new_acquisition_debt"),
        ("Stock consideration", "stock_consideration"),
        ("New buyer shares", "new_buyer_shares"),
        ("Assumed target net debt", "assumed_target_net_debt"),
    ):
        print(f"| {label} | {result['purchase'][key]:,.2f} |")
    print("\nPurchase price allocation")
    print("| Item | Amount |")
    print("|---|---:|")
    for label, key in (
        ("Target book equity", "target_book_equity"),
        ("PPE step-up", "ppe_step_up"),
        ("Identifiable intangibles", "identifiable_intangibles"),
        ("Deferred tax liability", "deferred_tax_liability"),
        ("Fair value of net identifiable assets", "fair_value_net_identifiable_assets"),
        ("Goodwill", "goodwill"),
    ):
        print(f"| {label} | {result['purchase_price_allocation'][key]:,.2f} |")
    print("| Year | Buyer standalone EPS | Pro forma EPS | Accretion / (dilution) |")
    print("|---:|---:|---:|---:|")
    for row in result["eps_analysis"]:
        accretion = "n/a" if row["eps_accretion_pct"] is None else f"{row['eps_accretion_pct']:.1%}"
        print(f"| {row['year']} | {row['standalone_buyer_eps']:,.2f} | {row['pro_forma_eps']:,.2f} | {accretion} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

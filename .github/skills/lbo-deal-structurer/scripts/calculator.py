#!/usr/bin/env python3
"""LBO debt paydown, liquidity, exit MOIC, and sponsor IRR schedule."""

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


def vector(data, key, length, low=None):
    raw = data.get(key)
    if not isinstance(raw, list) or len(raw) != length:
        raise ValueError(f"{key} must contain exactly {length} annual values.")
    values = np.array(raw, dtype=float)
    if not np.all(np.isfinite(values)) or (low is not None and np.any(values < low)):
        raise ValueError(f"{key} contains invalid values.")
    return values


def calculate(data):
    if not isinstance(data, dict):
        raise ValueError("Input must be a JSON object.")
    currency = data.get("currency")
    if not isinstance(currency, str) or not currency.strip():
        raise ValueError("currency must be a non-empty unit label.")
    growth = data.get("ebitda_growth_rates")
    if not isinstance(growth, list) or not growth:
        raise ValueError("ebitda_growth_rates must be a non-empty array.")
    years = len(growth)
    growth = np.array(growth, dtype=float)
    if not np.all(np.isfinite(growth)) or np.any(growth <= -1):
        raise ValueError("EBITDA growth rates must be finite and greater than -100%.")

    entry_ev = num(data, "entry_enterprise_value", 0)
    fees = num(data, "transaction_fees", 0)
    cash = num(data, "initial_cash", 0)
    minimum_cash = num(data, "minimum_cash", 0)
    entry_ebitda = num(data, "entry_ebitda", 0)
    exit_multiple = num(data, "exit_multiple", 0)
    tax_rate = num(data, "tax_rate", 0, 1)
    sweep_pct = num(data, "cash_sweep_pct", 0, 1)
    capex = vector(data, "capex", years, 0)
    da = vector(data, "da", years, 0)
    change_nwc = vector(data, "change_nwc", years)

    tranches = data.get("debt_tranches")
    if not isinstance(tranches, list) or not tranches:
        raise ValueError("debt_tranches must be a non-empty array.")
    debt_state = []
    for item in tranches:
        if not isinstance(item, dict) or not isinstance(item.get("name"), str):
            raise ValueError("Each debt tranche must have a name and terms.")
        priority = num(item, "priority", 1)
        if not priority.is_integer():
            raise ValueError("Debt tranche priority values must be integers.")
        debt_state.append({
            "name": item["name"],
            "balance": num(item, "amount", 0),
            "rate": num(item, "cash_interest_rate", 0, 1),
            "amort_pct": num(item, "mandatory_amortization_pct", 0, 1),
            "priority": int(priority),
        })
    if len({tranche["priority"] for tranche in debt_state}) != len(debt_state):
        raise ValueError("Debt tranche priority values must be unique.")

    funded_debt = sum(tranche["balance"] for tranche in debt_state)
    sponsor_equity = entry_ev + fees - funded_debt
    if sponsor_equity <= 0:
        raise ValueError("Entry enterprise value plus fees must exceed funded debt.")

    ebitda = entry_ebitda
    rows = []
    returns = []
    for year in range(1, years + 1):
        opening_debt = sum(tranche["balance"] for tranche in debt_state)
        interest = sum(tranche["balance"] * tranche["rate"] for tranche in debt_state)
        ebitda *= 1 + growth[year - 1]
        taxable_income = ebitda - da[year - 1] - interest
        cash_tax = max(0.0, taxable_income) * tax_rate
        fcf = ebitda - interest - cash_tax - capex[year - 1] - change_nwc[year - 1]
        cash += fcf

        mandatory_due = 0.0
        mandatory_paid = 0.0
        available = max(0.0, cash - minimum_cash)
        for tranche in sorted(debt_state, key=lambda item: item["priority"]):
            due = min(tranche["balance"], tranche["balance"] * tranche["amort_pct"])
            paid = min(due, available)
            tranche["balance"] -= paid
            cash -= paid
            available -= paid
            mandatory_due += due
            mandatory_paid += paid

        sweep_available = max(0.0, cash - minimum_cash) * sweep_pct
        sweep_paid = 0.0
        for tranche in sorted(debt_state, key=lambda item: item["priority"]):
            paid = min(tranche["balance"], sweep_available)
            tranche["balance"] -= paid
            cash -= paid
            sweep_available -= paid
            sweep_paid += paid

        closing_debt = sum(tranche["balance"] for tranche in debt_state)
        exit_ev = ebitda * exit_multiple
        proceeds = max(0.0, exit_ev - closing_debt + cash)
        moic = proceeds / sponsor_equity
        irr = -1.0 if moic == 0 else moic ** (1 / year) - 1
        row = {
            "year": year,
            "ebitda": ebitda,
            "cash_interest": interest,
            "cash_taxes": cash_tax,
            "free_cash_flow_before_debt_paydown": fcf,
            "mandatory_due": mandatory_due,
            "mandatory_paid": mandatory_paid,
            "mandatory_unpaid": mandatory_due - mandatory_paid,
            "cash_sweep_paid": sweep_paid,
            "closing_debt": closing_debt,
            "closing_cash": cash,
            "liquidity_shortfall_below_minimum": max(0.0, minimum_cash - cash),
            "exit_enterprise_value": exit_ev,
            "sponsor_proceeds": proceeds,
            "moic": moic,
            "irr": irr,
        }
        rows.append(row)
        returns.append({"year": year, "moic": moic, "irr": irr})

    return {
        "currency": currency,
        "entry": {
            "enterprise_value": entry_ev,
            "fees": fees,
            "funded_debt": funded_debt,
            "sponsor_equity": sponsor_equity,
            "entry_leverage": funded_debt / entry_ebitda if entry_ebitda else None,
        },
        "debt_tranches_at_exit": [{"name": item["name"], "balance": item["balance"]} for item in debt_state],
        "annual_schedule": rows,
        "exit_returns": returns,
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
    print(f"Sponsor equity: {result['entry']['sponsor_equity']:,.2f} | Entry leverage: {result['entry']['entry_leverage']}")
    print("| Year | EBITDA | Interest | Cash tax | FCF | Mandatory due | Mandatory paid | Unpaid | Sweep | Debt | Cash | MOIC | IRR |")
    print("|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for row in result["annual_schedule"]:
        print(
            f"| {row['year']} | {row['ebitda']:,.2f} | {row['cash_interest']:,.2f} | "
            f"{row['cash_taxes']:,.2f} | {row['free_cash_flow_before_debt_paydown']:,.2f} | "
            f"{row['mandatory_due']:,.2f} | {row['mandatory_paid']:,.2f} | "
            f"{row['mandatory_unpaid']:,.2f} | {row['cash_sweep_paid']:,.2f} | "
            f"{row['closing_debt']:,.2f} | {row['closing_cash']:,.2f} | "
            f"{row['moic']:.2f}x | {row['irr']:.1%} |"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

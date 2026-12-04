#!/usr/bin/env python3
"""Integrated operating model with linked IS, BS, CF, and debt checks."""

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np


def finite_number(obj, key, low=None, high=None):
    value = obj.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{key} must be a finite number.")
    value = float(value)
    if low is not None and value < low:
        raise ValueError(f"{key} must be at least {low}.")
    if high is not None and value > high:
        raise ValueError(f"{key} must be at most {high}.")
    return value


def vector(obj, key, length, low=None, high=None, strict_low=False):
    raw = obj.get(key)
    if not isinstance(raw, list) or len(raw) != length:
        raise ValueError(f"{key} must contain exactly {length} annual values.")
    values = np.array(raw, dtype=float)
    if not np.all(np.isfinite(values)):
        raise ValueError(f"{key} must contain only finite numbers.")
    if low is not None and (np.any(values <= low) if strict_low else np.any(values < low)):
        comparison = "greater than" if strict_low else "at least"
        raise ValueError(f"{key} values must be {comparison} {low}.")
    if high is not None and np.any(values > high):
        raise ValueError(f"{key} values must be at most {high}.")
    return values


def calculate(data):
    if not isinstance(data, dict) or not isinstance(data.get("assumptions"), dict):
        raise ValueError("Input must be an object with an assumptions object.")
    currency = data.get("currency")
    if not isinstance(currency, str) or not currency.strip():
        raise ValueError("currency must be a non-empty unit label.")
    years = data.get("years")
    if not isinstance(years, list) or not years or any(isinstance(year, bool) or not isinstance(year, int) for year in years):
        raise ValueError("years must be a non-empty array of integer forecast years.")
    if len(set(years)) != len(years):
        raise ValueError("Forecast years must be unique.")
    periods = len(years)
    assumptions = data["assumptions"]
    opening = data.get("opening_balance_sheet")
    if not isinstance(opening, dict):
        raise ValueError("opening_balance_sheet is required.")

    opening_fields = ("cash", "accounts_receivable", "inventory", "net_ppe", "accounts_payable", "debt", "share_capital", "retained_earnings")
    balances = {key: finite_number(opening, key) for key in opening_fields}
    for key in ("cash", "accounts_receivable", "inventory", "net_ppe", "accounts_payable", "debt", "share_capital"):
        if balances[key] < 0:
            raise ValueError(f"opening {key} cannot be negative.")
    opening_assets = balances["cash"] + balances["accounts_receivable"] + balances["inventory"] + balances["net_ppe"]
    opening_liabilities_equity = balances["accounts_payable"] + balances["debt"] + balances["share_capital"] + balances["retained_earnings"]
    opening_check = opening_assets - opening_liabilities_equity
    if abs(opening_check) > 0.01:
        raise ValueError(f"Opening balance sheet does not balance; difference is {opening_check:.6f}.")

    base_revenue = finite_number(data, "base_revenue", 0)
    growth = vector(assumptions, "revenue_growth", periods, low=-1, strict_low=True)
    ebitda_margin = vector(assumptions, "ebitda_margin", periods, 0, 1)
    cogs_pct = vector(assumptions, "cogs_pct_revenue", periods, 0, 1)
    da_pct = vector(assumptions, "da_pct_revenue", periods, 0, 1)
    tax_rate = vector(assumptions, "tax_rate", periods, 0, 1)
    interest_rate = vector(assumptions, "interest_rate", periods, 0, 1)
    ar_days = vector(assumptions, "ar_days", periods, 0)
    inventory_days = vector(assumptions, "inventory_days", periods, 0)
    ap_days = vector(assumptions, "ap_days", periods, 0)
    capex_pct = vector(assumptions, "capex_pct_revenue", periods, 0, 1)
    debt_draws = vector(assumptions, "debt_draws", periods, 0)
    debt_repayments = vector(assumptions, "debt_repayments", periods, 0)
    dividend_pct = vector(assumptions, "dividend_payout_pct", periods, 0, 1)

    income_statement = []
    cash_flow = []
    balance_sheet = []
    revenue = base_revenue
    previous_ar = balances["accounts_receivable"]
    previous_inventory = balances["inventory"]
    previous_ap = balances["accounts_payable"]
    opening_debt = balances["debt"]
    cash = balances["cash"]
    ppe = balances["net_ppe"]
    retained_earnings = balances["retained_earnings"]

    for index, year in enumerate(years):
        revenue *= 1 + growth[index]
        cogs = revenue * cogs_pct[index]
        gross_profit = revenue - cogs
        ebitda = revenue * ebitda_margin[index]
        if ebitda > gross_profit + 1e-8:
            raise ValueError(f"Year {year}: EBITDA cannot exceed gross profit under the supplied assumptions.")
        operating_expenses = gross_profit - ebitda
        da = revenue * da_pct[index]
        ebit = ebitda - da
        interest = opening_debt * interest_rate[index]
        ebt = ebit - interest
        taxes = max(0.0, ebt) * tax_rate[index]
        net_income = ebt - taxes

        ar = revenue * ar_days[index] / 365
        inventory = cogs * inventory_days[index] / 365
        ap = cogs * ap_days[index] / 365
        change_ar = ar - previous_ar
        change_inventory = inventory - previous_inventory
        change_ap = ap - previous_ap
        cfo = net_income + da - change_ar - change_inventory + change_ap
        capex = revenue * capex_pct[index]
        debt_repayment = debt_repayments[index]
        available_debt = opening_debt + debt_draws[index]
        if debt_repayment > available_debt + 1e-8:
            raise ValueError(f"Year {year}: debt repayment exceeds opening debt plus new draws.")
        dividends = max(0.0, net_income) * dividend_pct[index]
        cfi = -capex
        cff = debt_draws[index] - debt_repayment - dividends
        net_change_cash = cfo + cfi + cff
        cash += net_change_cash
        closing_debt = available_debt - debt_repayment
        ppe += capex - da
        if ppe < -1e-8:
            raise ValueError(f"Year {year}: net PP&E becomes negative.")
        ppe = max(0.0, ppe)
        retained_earnings += net_income - dividends

        assets = cash + ar + inventory + ppe
        liabilities = ap + closing_debt
        equity = balances["share_capital"] + retained_earnings
        balance_check = assets - liabilities - equity
        income_statement.append({
            "year": year, "revenue": revenue, "cogs": cogs, "gross_profit": gross_profit,
            "operating_expenses_ex_da": operating_expenses, "ebitda": ebitda, "da": da,
            "ebit": ebit, "interest_expense": interest, "taxes": taxes, "net_income": net_income,
        })
        cash_flow.append({
            "year": year, "net_income": net_income, "da_add_back": da, "change_ar": change_ar,
            "change_inventory": change_inventory, "change_ap": change_ap, "cfo": cfo,
            "capex": capex, "cfi": cfi, "debt_draws": debt_draws[index],
            "debt_repayments": debt_repayment, "dividends": dividends, "cff": cff,
            "net_change_cash": net_change_cash, "ending_cash": cash,
        })
        balance_sheet.append({
            "year": year, "cash": cash, "accounts_receivable": ar, "inventory": inventory,
            "net_ppe": ppe, "total_assets": assets, "accounts_payable": ap, "debt": closing_debt,
            "total_liabilities": liabilities, "share_capital": balances["share_capital"],
            "retained_earnings": retained_earnings, "total_equity": equity,
            "balance_check": balance_check,
        })
        previous_ar, previous_inventory, previous_ap = ar, inventory, ap
        opening_debt = closing_debt

    max_balance_check = max(abs(row["balance_check"]) for row in balance_sheet)
    return {
        "currency": currency,
        "opening_balance_check": opening_check,
        "max_forecast_balance_check": max_balance_check,
        "liquidity_warning_years": [row["year"] for row in cash_flow if row["ending_cash"] < 0],
        "income_statement": income_statement,
        "cash_flow_statement": cash_flow,
        "balance_sheet": balance_sheet,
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
    print(f"Maximum absolute balance check: {result['max_forecast_balance_check']:.8f}")
    if result["liquidity_warning_years"]:
        print(f"Liquidity warning: negative cash in {result['liquidity_warning_years']}")
    print("\nIncome statement")
    print("| Year | Revenue | COGS | EBITDA | D&A | EBIT | Interest | Taxes | Net income |")
    print("|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for row in result["income_statement"]:
        print(
            f"| {row['year']} | {row['revenue']:,.2f} | {row['cogs']:,.2f} | "
            f"{row['ebitda']:,.2f} | {row['da']:,.2f} | {row['ebit']:,.2f} | "
            f"{row['interest_expense']:,.2f} | {row['taxes']:,.2f} | {row['net_income']:,.2f} |"
        )
    print("\nCash flow statement")
    print("| Year | CFO | Capex | Debt draws | Repayments | Dividends | Net cash change | Ending cash |")
    print("|---:|---:|---:|---:|---:|---:|---:|---:|")
    for row in result["cash_flow_statement"]:
        print(
            f"| {row['year']} | {row['cfo']:,.2f} | {row['capex']:,.2f} | "
            f"{row['debt_draws']:,.2f} | {row['debt_repayments']:,.2f} | "
            f"{row['dividends']:,.2f} | {row['net_change_cash']:,.2f} | {row['ending_cash']:,.2f} |"
        )
    print("\nBalance sheet and debt schedule")
    print("| Year | Cash | AR | Inventory | Net PP&E | Assets | AP | Debt | Equity | Liabilities + equity | Check |")
    print("|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for row in result["balance_sheet"]:
        print(
            f"| {row['year']} | {row['cash']:,.2f} | {row['accounts_receivable']:,.2f} | "
            f"{row['inventory']:,.2f} | {row['net_ppe']:,.2f} | {row['total_assets']:,.2f} | "
            f"{row['accounts_payable']:,.2f} | {row['debt']:,.2f} | {row['total_equity']:,.2f} | "
            f"{row['total_liabilities'] + row['total_equity']:,.2f} | {row['balance_check']:.6f} |"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

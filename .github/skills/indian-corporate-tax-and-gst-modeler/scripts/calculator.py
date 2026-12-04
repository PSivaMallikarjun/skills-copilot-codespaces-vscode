#!/usr/bin/env python3
"""Compare Indian corporate tax regimes, deferred tax, and GST ITC funding drag."""

import argparse
import json
import math
import sys
from pathlib import Path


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
    rates = data.get("tax_rates")
    if not isinstance(rates, dict):
        raise ValueError("tax_rates must be an object.")
    rate_115baa = finite(rates.get("section_115baa_rate"), "section_115baa_rate", 0)
    mat_rate = finite(rates.get("mat_rate"), "mat_rate", 0)
    normal_rate = finite(rates.get("normal_regime_rate"), "normal_regime_rate", 0)
    surcharge = finite(rates.get("surcharge_rate"), "surcharge_rate", 0)
    cess = finite(rates.get("cess_rate"), "cess_rate", 0)
    if any(rate > 1 for rate in (rate_115baa, mat_rate, normal_rate, surcharge, cess)):
        raise ValueError("Tax and surcharge rates must be between 0 and 1.")
    multiplier = (1 + surcharge) * (1 + cess)
    income = data.get("taxable_income")
    if not isinstance(income, dict):
        raise ValueError("taxable_income must be an object.")
    base_115baa = finite(income.get("after_115baa_adjustments"), "taxable_income.after_115baa_adjustments")
    normal_base = finite(income.get("normal_regime"), "taxable_income.normal_regime")
    book_profit = finite(income.get("adjusted_book_profit_for_mat"), "taxable_income.adjusted_book_profit_for_mat")
    tax_115baa = max(0.0, base_115baa) * rate_115baa * multiplier
    normal_tax = max(0.0, normal_base) * normal_rate * multiplier
    mat = max(0.0, book_profit) * mat_rate * multiplier
    legacy_payable = max(normal_tax, mat)
    tax_comparison = {
        "section_115baa_tax": tax_115baa,
        "normal_regime_tax_before_mat": normal_tax,
        "mat_amount": mat,
        "legacy_regime_payable_higher_of_normal_tax_or_mat": legacy_payable,
        "lower_current_tax_scenario": "section_115baa" if tax_115baa <= legacy_payable else "normal_regime_or_mat",
        "current_tax_difference_115baa_vs_legacy": tax_115baa - legacy_payable,
    }
    deferred_rate = finite(rates.get("deferred_tax_rate"), "deferred_tax_rate", 0)
    temporary_differences = data.get("temporary_differences")
    if not isinstance(temporary_differences, list):
        raise ValueError("temporary_differences must be an array.")
    deferred_rows = []
    dtl_total = dta_total = 0.0
    for index, item in enumerate(temporary_differences):
        if not isinstance(item, dict):
            raise ValueError(f"temporary_differences[{index}] must be an object.")
        carrying = finite(item.get("companies_act_carrying_amount"), f"temporary_differences[{index}].companies_act_carrying_amount", 0)
        tax_base = finite(item.get("income_tax_act_tax_base"), f"temporary_differences[{index}].income_tax_act_tax_base", 0)
        classification = item.get("classification")
        if classification not in {"asset", "liability"}:
            raise ValueError(f"temporary_differences[{index}].classification must be asset or liability.")
        difference = carrying - tax_base if classification == "asset" else tax_base - carrying
        dtl = max(difference, 0.0) * deferred_rate
        dta = max(-difference, 0.0) * deferred_rate
        dtl_total += dtl
        dta_total += dta
        deferred_rows.append({
            "name": item.get("name", f"Temporary difference {index + 1}"),
            "classification": classification,
            "carrying_amount": carrying,
            "tax_base": tax_base,
            "taxable_temporary_difference": max(difference, 0.0),
            "deductible_temporary_difference": max(-difference, 0.0),
            "deferred_tax_liability": dtl,
            "deferred_tax_asset": dta,
        })
    gst = data.get("gst")
    if not isinstance(gst, dict):
        raise ValueError("gst must be an object.")
    sales = finite(gst.get("annual_taxable_sales"), "gst.annual_taxable_sales", 0)
    purchases = finite(gst.get("annual_taxable_purchases"), "gst.annual_taxable_purchases", 0)
    output_rate = finite(gst.get("output_gst_rate"), "gst.output_gst_rate", 0)
    input_rate = finite(gst.get("input_gst_rate"), "gst.input_gst_rate", 0)
    eligible_pct = finite(gst.get("eligible_itc_pct"), "gst.eligible_itc_pct", 0)
    if eligible_pct > 1:
        raise ValueError("gst.eligible_itc_pct must be between 0 and 1.")
    lag_days = finite(gst.get("itc_lag_days"), "gst.itc_lag_days", 0)
    if lag_days > 365:
        raise ValueError("gst.itc_lag_days cannot exceed 365.")
    wc_rate = finite(gst.get("working_capital_rate"), "gst.working_capital_rate", 0)
    output_tax = sales * output_rate
    eligible_itc = purchases * input_rate * eligible_pct
    blocked_itc = eligible_itc * lag_days / 365.0
    gst_result = {
        "output_gst": output_tax,
        "eligible_annual_input_tax_credit": eligible_itc,
        "net_gst_cash_payable_before_other_credits": output_tax - eligible_itc,
        "average_itc_blocked_by_lag": blocked_itc,
        "annual_working_capital_finance_cost": blocked_itc * wc_rate,
        "itc_lag_days": lag_days,
    }
    return {
        "currency": currency,
        "tax_rates": rates,
        "current_tax_comparison": tax_comparison,
        "deferred_tax": {
            "rate": deferred_rate,
            "temporary_differences": deferred_rows,
            "gross_deferred_tax_liability": dtl_total,
            "gross_deferred_tax_asset": dta_total,
            "net_deferred_tax_liability_before_recognition_assessment": dtl_total - dta_total,
        },
        "gst": gst_result,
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
    taxes = result["current_tax_comparison"]
    gst = result["gst"]
    print(json.dumps(result, indent=2, allow_nan=False))
    print(f"\nExecutive summary — Section 115BAA: {taxes['section_115baa_tax']:,.2f} | Legacy regime incl. MAT floor: {taxes['legacy_regime_payable_higher_of_normal_tax_or_mat']:,.2f} {result['currency']} | Estimated annual GST ITC finance cost: {gst['annual_working_capital_finance_cost']:,.2f}")
    print("\n| Tax scenario | Current tax |")
    print("|---|---:|")
    print(f"| Section 115BAA | {taxes['section_115baa_tax']:,.2f} |")
    print(f"| Normal tax | {taxes['normal_regime_tax_before_mat']:,.2f} |")
    print(f"| MAT | {taxes['mat_amount']:,.2f} |")
    print(f"| Legacy payable (higher of normal tax/MAT) | {taxes['legacy_regime_payable_higher_of_normal_tax_or_mat']:,.2f} |")
    print("\n| GST/ITC metric | Amount |")
    print("|---|---:|")
    for key in ("output_gst", "eligible_annual_input_tax_credit", "average_itc_blocked_by_lag", "annual_working_capital_finance_cost"):
        print(f"| {key.replace('_', ' ').title()} | {gst[key]:,.2f} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

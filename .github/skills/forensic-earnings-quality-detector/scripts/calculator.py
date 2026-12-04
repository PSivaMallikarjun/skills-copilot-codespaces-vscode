#!/usr/bin/env python3
"""Screen two-year financial statements with Beneish, Piotroski, and Sloan metrics."""

import argparse
import json
import math
import sys
from pathlib import Path


FIELDS = (
    "receivables", "sales", "gross_profit", "current_assets", "net_ppe",
    "depreciation", "selling_general_admin", "total_assets", "total_liabilities",
    "net_income", "operating_cash_flow", "long_term_debt", "current_liabilities",
    "shares_outstanding",
)


def finite(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be finite.")
    return float(value)


def calculate(data):
    if not isinstance(data, dict):
        raise ValueError("Input must be a JSON object.")
    currency = data.get("currency")
    if not isinstance(currency, str) or not currency.strip():
        raise ValueError("currency must be a non-empty unit label.")
    current, prior = data.get("current_year"), data.get("prior_year")
    if not isinstance(current, dict) or not isinstance(prior, dict):
        raise ValueError("current_year and prior_year must be objects.")
    years = []
    for label, source in (("current_year", current), ("prior_year", prior)):
        missing = set(FIELDS) - source.keys()
        if missing:
            raise ValueError(f"{label} is missing: {', '.join(sorted(missing))}.")
        values = {key: finite(source[key], f"{label}.{key}") for key in FIELDS}
        for key in ("receivables", "sales", "current_assets", "net_ppe", "depreciation", "selling_general_admin", "total_assets", "total_liabilities", "long_term_debt", "current_liabilities", "shares_outstanding"):
            if values[key] < 0:
                raise ValueError(f"{label}.{key} cannot be negative.")
        if values["sales"] <= 0 or values["total_assets"] <= 0 or values["shares_outstanding"] <= 0 or values["current_liabilities"] <= 0:
            raise ValueError(f"{label} sales, total_assets, shares_outstanding, and current_liabilities must be positive.")
        years.append(values)
    cur, prev = years
    if cur["depreciation"] + cur["net_ppe"] <= 0 or prev["depreciation"] + prev["net_ppe"] <= 0:
        raise ValueError("Depreciation plus net PPE must be positive in both years.")
    ratios = {
        "dsri": (cur["receivables"] / cur["sales"]) / (prev["receivables"] / prev["sales"]) if prev["receivables"] > 0 else None,
        "gmi": (prev["gross_profit"] / prev["sales"]) / (cur["gross_profit"] / cur["sales"]) if cur["gross_profit"] > 0 else None,
        "aqi": (1 - (cur["current_assets"] + cur["net_ppe"]) / cur["total_assets"]) / (1 - (prev["current_assets"] + prev["net_ppe"]) / prev["total_assets"]) if abs(1 - (prev["current_assets"] + prev["net_ppe"]) / prev["total_assets"]) > 1e-12 else None,
        "sgi": cur["sales"] / prev["sales"],
        "depi": (prev["depreciation"] / (prev["depreciation"] + prev["net_ppe"])) / (cur["depreciation"] / (cur["depreciation"] + cur["net_ppe"])) if cur["depreciation"] > 0 else None,
        "sgai": (cur["selling_general_admin"] / cur["sales"]) / (prev["selling_general_admin"] / prev["sales"]) if prev["selling_general_admin"] > 0 else None,
        "lvgi": (cur["total_liabilities"] / cur["total_assets"]) / (prev["total_liabilities"] / prev["total_assets"]) if prev["total_liabilities"] > 0 else None,
        "tata": (cur["net_income"] - cur["operating_cash_flow"]) / cur["total_assets"],
    }
    if any(value is None or not math.isfinite(value) for value in ratios.values()):
        raise ValueError("A Beneish component is undefined due to a zero denominator; provide valid positive financial bases.")
    beneish = -4.84 + 0.920 * ratios["dsri"] + 0.528 * ratios["gmi"] + 0.404 * ratios["aqi"] + 0.892 * ratios["sgi"] + 0.115 * ratios["depi"] - 0.172 * ratios["sgai"] + 4.679 * ratios["tata"] - 0.327 * ratios["lvgi"]
    current_roa = cur["net_income"] / cur["total_assets"]
    prior_roa = prev["net_income"] / prev["total_assets"]
    current_ratio = cur["current_assets"] / cur["current_liabilities"] if cur["current_liabilities"] > 0 else None
    prior_ratio = prev["current_assets"] / prev["current_liabilities"] if prev["current_liabilities"] > 0 else None
    criteria = {
        "positive_roa": current_roa > 0,
        "positive_operating_cash_flow": cur["operating_cash_flow"] > 0,
        "improving_roa": current_roa > prior_roa,
        "cash_flow_exceeds_net_income": cur["operating_cash_flow"] > cur["net_income"],
        "deleveraging": cur["long_term_debt"] / cur["total_assets"] < prev["long_term_debt"] / prev["total_assets"],
        "improving_current_ratio": current_ratio is not None and prior_ratio is not None and current_ratio > prior_ratio,
        "no_share_dilution": cur["shares_outstanding"] <= prev["shares_outstanding"],
        "improving_gross_margin": cur["gross_profit"] / cur["sales"] > prev["gross_profit"] / prev["sales"],
        "improving_asset_turnover": cur["sales"] / cur["total_assets"] > prev["sales"] / prev["total_assets"],
    }
    average_assets = (cur["total_assets"] + prev["total_assets"]) / 2
    sloan = (cur["net_income"] - cur["operating_cash_flow"]) / average_assets
    return {
        "currency": currency,
        "beneish_m_score": beneish,
        "beneish_screen_threshold": -1.78,
        "beneish_screen_flag": beneish > -1.78,
        "beneish_components": ratios,
        "piotroski_f_score": sum(criteria.values()),
        "piotroski_criteria": criteria,
        "sloan_accrual_ratio": sloan,
        "sloan_absolute_accrual_red_flag": abs(sloan) > 0.10,
        "sloan_red_flag_threshold_absolute": 0.10,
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
    print(f"\nExecutive summary — Beneish M-Score: {result['beneish_m_score']:.3f} ({'screen flag' if result['beneish_screen_flag'] else 'below screen threshold'}) | Piotroski F-Score: {result['piotroski_f_score']}/9 | Sloan accrual ratio: {result['sloan_accrual_ratio']:.2%}")
    print("\n| Piotroski criterion | Pass |")
    print("|---|---|")
    for criterion, passed in result["piotroski_criteria"].items():
        print(f"| {criterion.replace('_', ' ').title()} | {'Yes' if passed else 'No'} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

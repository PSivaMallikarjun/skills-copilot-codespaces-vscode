#!/usr/bin/env python3
"""Score supplied ESG indicators and quantify sustainability-linked finance metrics."""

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
    scale = finite(data.get("base_currency_units_per_reported_unit"), "base_currency_units_per_reported_unit", 0)
    if scale == 0:
        raise ValueError("base_currency_units_per_reported_unit must be positive.")
    ebitda = finite(data.get("ebitda"), "ebitda")
    revenue = finite(data.get("revenue"), "revenue", 0)
    if revenue == 0:
        raise ValueError("revenue must be positive.")
    scopes = data.get("emissions_tonnes")
    if not isinstance(scopes, dict) or not scopes:
        raise ValueError("emissions_tonnes must be a non-empty scope mapping.")
    emissions = {str(scope): finite(value, f"emissions_tonnes.{scope}", 0) for scope, value in scopes.items()}
    total_emissions = sum(emissions.values())
    carbon_price = finite(data.get("carbon_price_per_tonne"), "carbon_price_per_tonne", 0)
    carbon_cost_reported = total_emissions * carbon_price / scale
    weighted_scores = data.get("esg_score_components")
    if not isinstance(weighted_scores, list) or not weighted_scores:
        raise ValueError("esg_score_components must be a non-empty array.")
    score, total_weight = 0.0, 0.0
    for index, item in enumerate(weighted_scores):
        if not isinstance(item, dict):
            raise ValueError(f"esg_score_components[{index}] must be an object.")
        name = item.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"esg_score_components[{index}].name is required.")
        component_score = finite(item.get("score"), f"esg_score_components[{index}].score", 0)
        weight = finite(item.get("weight"), f"esg_score_components[{index}].weight", 0)
        if component_score > 100:
            raise ValueError("ESG component scores must be at most 100.")
        score += component_score * weight
        total_weight += weight
    if abs(total_weight - 1.0) > 1e-8:
        raise ValueError("ESG component weights must sum to 1.")
    kpis = data.get("sustainability_linked_loan_kpis")
    if not isinstance(kpis, list) or not kpis:
        raise ValueError("sustainability_linked_loan_kpis must be a non-empty array.")
    kpi_results = []
    for index, kpi in enumerate(kpis):
        if not isinstance(kpi, dict):
            raise ValueError(f"sustainability_linked_loan_kpis[{index}] must be an object.")
        baseline = finite(kpi.get("baseline"), f"kpi[{index}].baseline")
        target = finite(kpi.get("target"), f"kpi[{index}].target")
        current = finite(kpi.get("current"), f"kpi[{index}].current")
        direction = kpi.get("direction")
        if direction not in {"lower", "higher"}:
            raise ValueError(f"kpi[{index}].direction must be lower or higher.")
        achieved = current <= target if direction == "lower" else current >= target
        kpi_results.append({
            "name": kpi.get("name", f"KPI {index + 1}"),
            "baseline": baseline,
            "target": target,
            "current": current,
            "direction": direction,
            "target_achieved": achieved,
            "improved_vs_baseline": current <= baseline if direction == "lower" else current >= baseline,
        })
    loan = data.get("loan_margin")
    if not isinstance(loan, dict):
        raise ValueError("loan_margin must be an object.")
    step_up = finite(loan.get("step_up_bps"), "loan_margin.step_up_bps", 0)
    step_down = finite(loan.get("step_down_bps"), "loan_margin.step_down_bps", 0)
    achieved_all = all(item["target_achieved"] for item in kpi_results)
    margin_adjustment = -step_down if achieved_all else step_up
    bond = data.get("green_bond")
    if not isinstance(bond, dict):
        raise ValueError("green_bond must be an object.")
    proceeds = finite(bond.get("proceeds"), "green_bond.proceeds", 0)
    eligible = finite(bond.get("eligible_green_expenditure"), "green_bond.eligible_green_expenditure", 0)
    framework = bond.get("alignment_framework")
    if not isinstance(framework, str) or not framework.strip():
        raise ValueError("green_bond.alignment_framework must be a non-empty label.")
    allocated = min(proceeds, eligible)
    alignment = allocated / proceeds if proceeds > 0 else None
    return {
        "currency": currency,
        "reported_unit_scale": scale,
        "weighted_esg_score": score,
        "total_emissions_tonnes": total_emissions,
        "emissions_by_scope_tonnes": emissions,
        "emissions_intensity_tonnes_per_reported_revenue_unit": total_emissions / revenue,
        "carbon_cost": carbon_cost_reported,
        "carbon_adjusted_ebitda": ebitda - carbon_cost_reported,
        "sustainability_linked_loan": {
            "kpis": kpi_results,
            "all_targets_achieved": achieved_all,
            "margin_adjustment_bps": margin_adjustment,
            "margin_outcome": "step_down" if achieved_all else "step_up",
        },
        "green_bond": {
            "alignment_framework": framework,
            "proceeds": proceeds,
            "eligible_green_expenditure": eligible,
            "allocated_eligible_proceeds": allocated,
            "alignment_pct": alignment,
            "unallocated_proceeds": max(0.0, proceeds - allocated),
        },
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
    loan = result["sustainability_linked_loan"]
    bond = result["green_bond"]
    alignment = "n/a" if bond["alignment_pct"] is None else f"{bond['alignment_pct']:.2%}"
    print(json.dumps(result, indent=2, allow_nan=False))
    print(f"\nExecutive summary — ESG score: {result['weighted_esg_score']:.1f}/100 | Carbon-adjusted EBITDA: {result['carbon_adjusted_ebitda']:,.2f} {result['currency']} | SLL margin: {loan['margin_adjustment_bps']:+.0f} bps | Green bond allocated alignment: {alignment}")
    print("\n| KPI | Baseline | Target | Current | Achieved |")
    print("|---|---:|---:|---:|---|")
    for row in loan["kpis"]:
        print(f"| {row['name']} | {row['baseline']:,.3f} | {row['target']:,.3f} | {row['current']:,.3f} | {'Yes' if row['target_achieved'] else 'No'} |")
    print("\n| Bond allocation | Amount |")
    print("|---|---:|")
    print(f"| Proceeds | {bond['proceeds']:,.2f} |")
    print(f"| Eligible expenditure allocated | {bond['allocated_eligible_proceeds']:,.2f} |")
    print(f"| Unallocated proceeds | {bond['unallocated_proceeds']:,.2f} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

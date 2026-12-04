#!/usr/bin/env python3
"""Allocate a constrained capital budget using LP and binary MILP models."""

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linprog, milp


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
    budget = finite(data.get("budget"), "budget", 0)
    projects = data.get("projects")
    if not isinstance(projects, list) or not projects:
        raise ValueError("projects must be a non-empty array.")
    names, costs, npvs = [], [], []
    for index, project in enumerate(projects):
        if not isinstance(project, dict):
            raise ValueError(f"projects[{index}] must be an object.")
        name = project.get("name")
        if not isinstance(name, str) or not name.strip() or name in names:
            raise ValueError("Project names must be non-empty and unique.")
        names.append(name)
        costs.append(finite(project.get("capital_cost"), f"projects[{index}].capital_cost", 0))
        if costs[-1] == 0:
            raise ValueError(f"projects[{index}].capital_cost must be positive.")
        npvs.append(finite(project.get("npv"), f"projects[{index}].npv"))
    if len(projects) > 100:
        raise ValueError("At most 100 projects are supported.")
    groups = data.get("mutually_exclusive_groups", [])
    if not isinstance(groups, list):
        raise ValueError("mutually_exclusive_groups must be an array.")
    rows = [costs]
    limits = [budget]
    for index, group in enumerate(groups):
        if not isinstance(group, list) or len(group) < 2 or any(name not in names for name in group) or len(set(group)) != len(group):
            raise ValueError(f"mutually_exclusive_groups[{index}] must contain at least two distinct known project names.")
        rows.append([1.0 if name in group else 0.0 for name in names])
        limits.append(1.0)
    constraints = np.asarray(rows, dtype=float)
    limits = np.asarray(limits, dtype=float)
    lp = linprog(-np.asarray(npvs), A_ub=constraints, b_ub=limits, bounds=[(0.0, 1.0)] * len(projects), method="highs")
    if not lp.success:
        raise RuntimeError(f"Continuous LP solver failed: {lp.message}")
    milp_result = milp(
        c=-np.asarray(npvs),
        integrality=np.ones(len(projects), dtype=int),
        bounds=Bounds(np.zeros(len(projects)), np.ones(len(projects))),
        constraints=LinearConstraint(constraints, -np.inf, limits),
    )
    if not milp_result.success or milp_result.x is None:
        raise RuntimeError(f"Binary MILP solver failed: {milp_result.message}")
    integer_selection = np.rint(milp_result.x).astype(int)
    selected = [names[i] for i, flag in enumerate(integer_selection) if flag]
    continuous_rows = []
    for index, project in enumerate(projects):
        fraction = float(lp.x[index])
        continuous_rows.append({"name": names[index], "fraction": fraction, "capital_allocated": fraction * costs[index], "npv_contribution": fraction * npvs[index]})
    integer_rows = []
    for index, project in enumerate(projects):
        flag = int(integer_selection[index])
        integer_rows.append({"name": names[index], "selected": bool(flag), "capital_allocated": flag * costs[index], "npv_contribution": flag * npvs[index]})
    return {
        "currency": currency,
        "budget": budget,
        "continuous_lp": {
            "total_capital_allocated": float(np.dot(lp.x, costs)),
            "total_npv": float(np.dot(lp.x, npvs)),
            "project_allocations": continuous_rows,
        },
        "binary_milp": {
            "total_capital_allocated": float(np.dot(integer_selection, costs)),
            "total_npv": float(np.dot(integer_selection, npvs)),
            "selected_projects": selected,
            "project_allocations": integer_rows,
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="Path to JSON assumptions.")
    args = parser.parse_args()
    try:
        result = calculate(json.loads(args.input.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError, TypeError, ValueError, OverflowError, RuntimeError) as error:
        print(f"Input/calculation error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    lp = result["continuous_lp"]
    ip = result["binary_milp"]
    print(f"\nExecutive summary — Continuous LP NPV: {lp['total_npv']:,.2f} | Binary MILP NPV: {ip['total_npv']:,.2f} {result['currency']} | Capital used: {ip['total_capital_allocated']:,.2f} / {result['budget']:,.2f}")
    print("\n| Project | LP fraction | LP NPV | MILP selected | MILP NPV |")
    print("|---|---:|---:|---|---:|")
    for lp_row, int_row in zip(lp["project_allocations"], ip["project_allocations"]):
        print(f"| {lp_row['name']} | {lp_row['fraction']:.2%} | {lp_row['npv_contribution']:,.2f} | {'Yes' if int_row['selected'] else 'No'} | {int_row['npv_contribution']:,.2f} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

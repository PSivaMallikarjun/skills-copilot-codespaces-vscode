#!/usr/bin/env python3
"""Run a configurable SEBI LODR RPT and periodic-disclosure completeness screen."""

import argparse
import json
import math
import sys
from pathlib import Path


CHECKLIST_FIELDS = (
    "audit_committee_approval_policy_in_place",
    "related_party_transaction_policy_in_place",
    "half_yearly_rpt_disclosure_filed",
    "quarterly_compliance_report_filed",
    "annual_secretarial_compliance_report_filed",
)


def finite(value, name, minimum=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be finite.")
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} must be at least {minimum}.")
    return float(value)


def calculate(data):
    if not isinstance(data, dict):
        raise ValueError("Input must be a JSON object.")
    turnover = finite(data.get("annual_consolidated_turnover_inr_crore"), "annual_consolidated_turnover_inr_crore", 0)
    if turnover == 0:
        raise ValueError("annual_consolidated_turnover_inr_crore must be positive.")
    threshold_cap = finite(data.get("materiality_cap_inr_crore", 1000.0), "materiality_cap_inr_crore", 0)
    turnover_pct = finite(data.get("materiality_turnover_pct", 0.10), "materiality_turnover_pct", 0)
    if turnover_pct > 1:
        raise ValueError("materiality_turnover_pct must be between 0 and 1.")
    materiality_threshold = min(threshold_cap, turnover * turnover_pct)
    transactions = data.get("transactions")
    if not isinstance(transactions, list):
        raise ValueError("transactions must be an array.")
    aggregate_by_party = {}
    for index, transaction in enumerate(transactions):
        if not isinstance(transaction, dict):
            raise ValueError(f"transactions[{index}] must be an object.")
        related = transaction.get("related_party")
        if not isinstance(related, bool):
            raise ValueError(f"transactions[{index}].related_party must be boolean.")
        if related:
            party = transaction.get("related_party_name")
            if not isinstance(party, str) or not party.strip():
                raise ValueError(f"transactions[{index}].related_party_name is required for related-party transactions.")
            amount = finite(transaction.get("amount_inr_crore"), f"transactions[{index}].amount_inr_crore", 0)
            aggregate_by_party[party] = aggregate_by_party.get(party, 0.0) + amount
    transaction_results = []
    for index, transaction in enumerate(transactions):
        if not isinstance(transaction, dict):
            raise ValueError(f"transactions[{index}] must be an object.")
        name = transaction.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"transactions[{index}].name is required.")
        amount = finite(transaction.get("amount_inr_crore"), f"transactions[{index}].amount_inr_crore", 0)
        related = transaction.get("related_party")
        if not isinstance(related, bool):
            raise ValueError(f"transactions[{index}].related_party must be boolean.")
        if not related:
            transaction_results.append({
                "name": name,
                "amount_inr_crore": amount,
                "related_party": False,
                "material": False,
                "status": "not_rpt",
                "checks": [],
            })
            continue
        party = transaction["related_party_name"]
        exempt = transaction.get("exemption_claimed", False)
        if not isinstance(exempt, bool):
            raise ValueError(f"transactions[{index}].exemption_claimed must be boolean.")
        aggregate_amount = aggregate_by_party[party]
        material = aggregate_amount > materiality_threshold
        checks = []
        for key, label, required in (
            ("audit_committee_prior_approval", "Prior audit-committee approval", True),
            ("shareholder_prior_approval", "Prior shareholder approval for material RPT", material),
            ("included_in_half_yearly_disclosure", "Half-yearly RPT disclosure", True),
        ):
            actual = transaction.get(key)
            if not isinstance(actual, bool):
                raise ValueError(f"transactions[{index}].{key} must be boolean.")
            if exempt and required and key != "included_in_half_yearly_disclosure":
                status = "review_required"
            else:
                status = "pass" if not required or actual else "gap"
            checks.append({"check": label, "status": status, "evidence_provided": actual})
        statuses = {row["status"] for row in checks}
        overall = "gap" if "gap" in statuses else "review_required" if "review_required" in statuses else "pass"
        transaction_results.append({
            "name": name,
            "amount_inr_crore": amount,
            "related_party_name": party,
            "aggregate_related_party_amount_inr_crore": aggregate_amount,
            "related_party": True,
            "material": material,
            "exemption_claimed": exempt,
            "status": overall,
            "checks": checks,
        })
    checklist = data.get("periodic_disclosure_checklist")
    if not isinstance(checklist, dict):
        raise ValueError("periodic_disclosure_checklist must be an object.")
    checklist_results = []
    for key in CHECKLIST_FIELDS:
        value = checklist.get(key)
        if not isinstance(value, bool):
            raise ValueError(f"periodic_disclosure_checklist.{key} must be boolean.")
        checklist_results.append({"check": key.replace("_", " ").title(), "status": "pass" if value else "gap"})
    statuses = [row["status"] for row in checklist_results]
    statuses.extend(row["status"] for transaction in transaction_results for row in transaction["checks"])
    overall_status = "gap" if "gap" in statuses else "review_required" if "review_required" in statuses else "pass"
    return {
        "currency": "INR Crores",
        "annual_consolidated_turnover_inr_crore": turnover,
        "configured_material_rpt_threshold_inr_crore": materiality_threshold,
        "threshold_basis": "Lower of configured cap and configured percentage of annual consolidated turnover; verify the applicable LODR text and amendments.",
        "periodic_disclosure_checks": checklist_results,
        "related_party_transactions": transaction_results,
        "overall_status": overall_status,
        "disclaimer": "Document-completeness screen only; not a legal opinion or a determination that an exemption applies.",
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
    print(f"\nExecutive summary — Configured material RPT threshold: INR {result['configured_material_rpt_threshold_inr_crore']:,.2f} Crores | Screen: {result['overall_status']}")
    print("\n| Disclosure checklist item | Status |")
    print("|---|---|")
    for row in result["periodic_disclosure_checks"]:
        print(f"| {row['check']} | {row['status']} |")
    print("\n| Related-party transaction | Amount (INR Cr) | Party aggregate (INR Cr) | Material | Status |")
    print("|---|---:|---:|---|---|")
    for row in result["related_party_transactions"]:
        aggregate = row.get("aggregate_related_party_amount_inr_crore")
        aggregate_text = "n/a" if aggregate is None else f"{aggregate:,.2f}"
        print(f"| {row['name']} | {row['amount_inr_crore']:,.2f} | {aggregate_text} | {'Yes' if row['material'] else 'No'} | {row['status']} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

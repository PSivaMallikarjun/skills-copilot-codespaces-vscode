---
name: sebi-lodr-and-disclosure-auditor
description: >-
  Use for a SEBI LODR disclosure completeness screen, listed-company
  related-party transactions, configured materiality thresholds, audit
  committee and shareholder approval evidence, periodic RPT disclosures, and
  compliance checklist preparation.
license: MIT
---

# SEBI LODR and Disclosure Auditor

## Objective & Business Value

Organize related-party transaction approvals and periodic filing evidence into
a configurable checklist that highlights missing documentation and items
requiring legal review.

## Required Inputs

Provide annual consolidated turnover in INR Crores, configured materiality cap
and turnover percentage, transaction records (including a consistent
`related_party_name` for each RPT so amounts can be aggregated), and a
`periodic_disclosure_checklist`. Each related-party transaction includes its
amount, prior audit-committee approval, shareholder approval, half-yearly
disclosure evidence, and optional `exemption_claimed`.

## Financial Methodology & Formulas

- Configured threshold = lower of the supplied monetary cap and supplied
  percentage × annual consolidated turnover.
- Related-party amounts are aggregated by counterparty; transactions for a
  counterparty are flagged material when their aggregate exceeds that threshold.
- Related-party approval/disclosure booleans are reported as pass or gap;
  claimed exemptions are marked for review, not accepted automatically.
- Periodic filing booleans are surfaced individually; no filing deadline is
  inferred by the calculator.

## Execution Workflow

1. Confirm the currently effective SEBI LODR text, exchange circulars,
   amendments, transaction aggregation, exemptions, approval scope, and
   reporting dates with company counsel/company secretary.
2. Run:
   `python .github/skills/sebi-lodr-and-disclosure-auditor/scripts/calculator.py --input .github/skills/sebi-lodr-and-disclosure-auditor/examples/sample_input.json`
3. Trace every pass/gap to board, audit-committee, shareholder, and exchange
   records; escalate exemptions and threshold interpretation.

## Edge-Case Guardrails

- Materiality cap and percentage are configurable assumptions, not hard-coded
  statements of current law. Verify the applicable version and transaction
  aggregation rules.
- The tool checks evidence flags and does not determine whether a party is
  related, an exemption applies, or an approval is legally sufficient.
- Missing boolean evidence is rejected rather than treated as compliant.
- This is a document-completeness aid, not legal advice or a compliance
  certification.

## Output Presentation Standard

Lead with the configured threshold and overall pass/gap/review status. Include
a periodic-disclosure checklist and a transaction table with amount,
materiality, and approval/disclosure status in INR Crores.

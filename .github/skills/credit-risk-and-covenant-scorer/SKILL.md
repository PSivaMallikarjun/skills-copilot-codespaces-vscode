---
name: credit-risk-and-covenant-scorer
description: >-
  Use for borrower credit analysis, DSCR, net debt/EBITDA, EBIT interest
  coverage, quarterly loan covenant headroom, working capital, and the original
  Altman Z-Score for public manufacturing companies.
license: MIT
---

# Credit Risk and Covenant Scorer

## Objective & Business Value

Measure leverage, debt-service capacity, interest coverage, and covenant
headroom over quarterly financial periods, with a clearly identified Altman
Z-score variant.

## Required Inputs

Provide `currency`, covenants (`maximum_net_debt_to_ebitda`, `minimum_dscr`,
`minimum_interest_coverage`), and a `quarters` array. Each quarter has
`period`, `ebitda`, `cfads`, `total_debt`, `cash`, `interest_expense`,
`scheduled_principal`, `revenue`, `total_assets`, `retained_earnings`, `ebit`,
`market_equity`, `total_liabilities`, `current_assets`, and
`current_liabilities`. Amounts share the same currency/unit.

## Financial Methodology & Formulas

- Net debt / EBITDA = `(total debt − cash) / EBITDA`.
- DSCR = `CFADS / (interest expense + scheduled principal)`; interest coverage
  = `EBIT / interest expense`.
- Covenant headroom = leverage maximum minus actual leverage; DSCR/interest
  coverage headroom = actual less minimum.
- Original public-company manufacturing Altman Z =
  `1.2 WC/TA + 1.4 RE/TA + 3.3 EBIT/TA + 0.6 market equity/total liabilities
  + sales/TA`.

## Execution Workflow

1. Reconcile debt, cash, CFADS, debt service, and covenant definitions to the
   executed facility agreement and reporting period.
2. Run:
   `python .github/skills/credit-risk-and-covenant-scorer/scripts/calculator.py --input .github/skills/credit-risk-and-covenant-scorer/examples/sample_input.json`
3. Highlight negative headroom and data gaps; confirm whether Z-score inputs
   are appropriate for the company's industry and listing status.

## Edge-Case Guardrails

- Negative EBITDA, zero debt service, or zero denominators make affected ratios
  unavailable; never replace unavailable metrics with zero.
- Cash may exceed debt, producing negative net debt. Covenant tests must follow
  the contract's definition, including any cash netting cap.
- The original Altman model is not validated here for private firms,
  non-manufacturers, financial institutions, or Indian-specific distress
  thresholds.
- This screen is not a credit rating or lending decision.

## Output Presentation Standard

Lead with period count, currency, and lowest covenant headroom. Include a
quarterly Markdown table with leverage, DSCR, interest coverage, Z-score, and
headroom; label unavailable ratios explicitly.

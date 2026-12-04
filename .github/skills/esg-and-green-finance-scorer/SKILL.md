---
name: esg-and-green-finance-scorer
description: >-
  Use for ESG indicator scoring, sustainability-linked loan KPI testing and
  margin adjustments, scope 1/2/3 emissions, carbon intensity, carbon-adjusted
  EBITDA, green bond use-of-proceeds allocation, and alignment screening.
license: MIT
---

# ESG and Green Finance Scorer

## Objective & Business Value

Translate supplied ESG ratings and environmental data into a weighted score,
carbon-cost sensitivity, sustainability-linked KPI outcomes, and green
proceeds allocation metrics.

## Required Inputs

Provide `currency`, `base_currency_units_per_reported_unit`, `revenue`,
`ebitda`, scope emissions in `emissions_tonnes`, and
`carbon_price_per_tonne`. `esg_score_components` must contain 0–100 scores and
weights summing to one. Each loan KPI has `baseline`, `target`, `current`, and
direction (`lower` or `higher`). `loan_margin` contains step-up/down bps;
`green_bond` includes framework, proceeds, and eligible expenditure.

## Financial Methodology & Formulas

- Weighted ESG score = Σ score × weight.
- Carbon cost = total scope 1/2/3 emissions × carbon price per tonne ÷ base
  currency units per reported currency unit.
- Carbon-adjusted EBITDA = reported EBITDA − estimated carbon cost.
- KPI achievement tests current performance against each stated direction and
  target. Margin steps down only if every target is met; otherwise it steps up.
- Indicative green allocation = lesser of eligible green expenditure and bond
  proceeds; alignment percentage = allocated eligible proceeds / total
  proceeds.

## Execution Workflow

1. Validate emissions boundaries, assurance, carbon price basis, ESG scoring
   methodology, KPI observation dates, and green eligibility evidence.
2. Run:
   `python .github/skills/esg-and-green-finance-scorer/scripts/calculator.py --input .github/skills/esg-and-green-finance-scorer/examples/sample_input.json`
3. Separate issuer-reported inputs from verified data; disclose all unit
   conversions and KPI misses.

## Edge-Case Guardrails

- Reject non-finite or negative emissions, revenue ≤ 0, and ESG weights that
  do not sum to one.
- Zero bond proceeds makes alignment percentage unavailable; expenditure above
  proceeds is capped at proceeds for the allocation ratio.
- The carbon price is a scenario assumption, not a recognized provision or
  forecast liability.
- Neither a score nor allocation ratio is a certification of ESG quality,
  green eligibility, or regulatory compliance.

## Output Presentation Standard

Present weighted ESG score, emissions and intensity, carbon-adjusted EBITDA,
KPI achievement/margin adjustment table, and green proceeds allocation table.
Show currency units, scale, and issuer-reported status.

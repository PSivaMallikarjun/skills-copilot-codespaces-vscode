---
name: saas-and-unit-economics-profiler
description: >-
  Use for SaaS metrics and subscription unit economics including LTV/CAC,
  customer acquisition cost payback, gross-margin-adjusted LTV, net dollar
  retention (NDR), Rule of 40, annual recurring revenue growth, and burn multiple.
  Trigger when asked to assess SaaS efficiency, retention, growth/profit
  trade-offs, or customer cohort economics.
license: MIT
---

# SaaS & Unit Economics Profiler

## Objective & Business Value

Translate customer-level acquisition/retention assumptions and company-level
ARR, margin, and burn into interpretable unit economics while exposing periods
and denominators.

## Required Inputs

JSON fields: `currency`, `monthly_arpu`, `gross_margin_pct`, `monthly_logo_churn_pct`,
`cac`, `starting_mrr`, `expansion_mrr`, `contraction_mrr`, `churned_mrr`,
`ending_mrr`, `arr_growth_pct`, `ebitda_margin_pct`, `net_burn`, and
`net_new_arr`. Currency amounts and measurement periods must be consistent.
Rates are decimals.

## Financial Methodology & Formulas

- Gross-margin-adjusted LTV = monthly ARPU × gross margin ÷ monthly logo churn.
- CAC payback months = CAC ÷ (monthly ARPU × gross margin).
- NDR = (starting MRR + expansion MRR − contraction MRR − churned MRR) ÷
  starting MRR.
- Rule of 40 = ARR growth rate + EBITDA margin, both on the same annual period.
- Burn multiple = net burn ÷ net new ARR. State whether net burn is a positive
  cash outflow and whether net new ARR is positive.
- LTV/CAC = LTV ÷ CAC.

## Execution Workflow

1. Confirm whether ARPU and churn are monthly, CAC and burn periods, gross
   margin basis, and whether net new ARR includes churn/contraction.
2. Run:
   `python .github/skills/saas-and-unit-economics-profiler/scripts/calculator.py --input .github/skills/saas-and-unit-economics-profiler/examples/sample_input.json`
   (from this skill folder: `python scripts/calculator.py --input examples/sample_input.json`).
3. Present metrics with period definitions and identify missing cohort or
   segmentation detail before recommending operating changes.

## Edge-Case Guardrails

- Reject non-finite inputs, negative customer economics, invalid percentages,
  and zero CAC where a multiple is requested.
- Zero churn makes steady-state LTV mathematically unbounded; report unavailable,
  not infinity. Zero new ARR makes burn multiple unavailable.
- A zero or negative starting MRR makes NDR undefined; negative net new ARR may
  produce a negative burn multiple and must be flagged.
- LTV is a simplified steady-state estimate, not discounted cohort cash flow;
  do not compare it across inconsistent gross-margin/churn periods.
- Rule of 40 is a heuristic, not a valuation or covenant threshold.

## Output Presentation Standard

Start with an executive summary naming the measurement period. Include a
Markdown metric table with formula, value, units, and status; call out NDR
reconciliation to ending MRR and any undefined or negative-denominator metrics.

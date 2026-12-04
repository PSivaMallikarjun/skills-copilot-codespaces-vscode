---
name: variance-commentary-writer
description: >-
  Use for actual-versus-budget revenue variance analysis, price-volume-mix
  bridges, foreign-exchange effects, EBITDA variance, management commentary,
  and board-ready MD&A. Trigger when asked to explain performance against plan,
  quantify product-level PVM/FX drivers, or draft financial variance narrative
  from supplied actual and budget data.
license: MIT
---

# Variance Commentary Writer

## Objective & Business Value

Reconcile product-level budget revenue to actual revenue through an additive,
auditable price-volume-mix-FX bridge and generate concise management commentary
that describes the measured drivers without inventing causal explanations.

## Required Inputs

Provide `currency`, `budget_ebitda`, `actual_ebitda`, and a non-empty `products`
array. Each product has `name`, `budget_volume`, `actual_volume`, `budget_price`,
`actual_price`, `budget_fx`, and `actual_fx`. FX rates convert local price
currency to the reporting currency; use 1 when no translation applies.

## Financial Methodology & Formulas

- Budget revenue = Σ budget volume × budget price × budget FX.
- Actual revenue = Σ actual volume × actual price × actual FX.
- Budget weighted unit value = budget revenue ÷ budget total volume.
- Volume variance = (actual total volume − budget total volume) × budget weighted
  unit value.
- Mix variance = revenue at actual volumes and budget prices/FX − budget revenue
  − volume variance.
- Price variance = Σ actual volume × (actual price − budget price) × budget FX.
- FX variance = Σ actual volume × actual price × (actual FX − budget FX).
- The four bridge components must reconcile to actual revenue − budget revenue.
  EBITDA variance = actual EBITDA − budget EBITDA.

## Execution Workflow

1. Confirm product mapping, quantity units, local currencies, FX convention,
   period, and whether the price basis includes discounts/rebates.
2. Run:
   `python .github/skills/variance-commentary-writer/scripts/calculator.py --input .github/skills/variance-commentary-writer/examples/sample_input.json`
   (from this skill folder: `python scripts/calculator.py --input examples/sample_input.json`).
3. Reconcile bridge total to reported revenue variance before drafting the
   narrative. Label any unmodeled drivers as residuals, not explanations.

## Edge-Case Guardrails

- Reject missing/duplicate product names, negative quantities, non-finite
  amounts, and non-positive FX rates.
- Zero budget volume makes unit-volume decomposition undefined; stop with an
  explicit input error rather than inventing a mix/volume allocation.
- Negative price or revenue is invalid for this sales bridge; returns/credits
  should be modeled separately with a clearly stated convention.
- The bridge is an ordered decomposition; do not call price, volume, and mix
  effects uniquely causal or independent.
- Commentary may describe quantified favorable/unfavorable directions only;
  do not infer market, execution, or customer causes without evidence.

## Output Presentation Standard

Start with an executive summary of budget revenue, actual revenue, absolute and
percentage variance, and EBITDA variance. Include a Markdown bridge table with
price, volume, mix, FX, total, and reconciliation difference, followed by a
short board-ready paragraph grounded only in supplied figures.

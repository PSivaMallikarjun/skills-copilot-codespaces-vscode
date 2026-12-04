---
name: working-capital-and-dupont-analyzer
description: >-
  Use for working-capital efficiency, days sales outstanding (DSO), days
  inventory outstanding (DIO), days payable outstanding (DPO), cash conversion
  cycle (CCC), and five-step DuPont ROE decomposition. Trigger when asked to
  analyze balance-sheet operating efficiency, explain return on equity, or
  compare working capital and profitability across periods.
license: MIT
---

# Working Capital & DuPont Analyzer

## Objective & Business Value

Measure operating cash conversion and decompose ROE into operating margin,
asset utilization, leverage, tax burden, and interest burden to separate
operating performance from financing effects.

## Required Inputs

JSON has `currency` and a non-empty `periods` array. Each period contains
`year`, `revenue`, `cogs`, `net_income`, `ebit`, `ebt`, and `opening` / `closing`
objects with `accounts_receivable`, `inventory`, `accounts_payable`,
`total_assets`, and `equity`. Use consistent period-end balance definitions.

## Financial Methodology & Formulas

- Average balance = (opening balance + closing balance) ÷ 2.
- DSO = average AR ÷ revenue × 365; DIO = average inventory ÷ COGS × 365;
  DPO = average AP ÷ COGS × 365; CCC = DSO + DIO − DPO.
- Five-step DuPont ROE = tax burden × interest burden × EBIT margin × asset
  turnover × financial leverage.
- Tax burden = net income ÷ EBT; interest burden = EBT ÷ EBIT; EBIT margin =
  EBIT ÷ revenue; asset turnover = revenue ÷ average assets; financial leverage =
  average assets ÷ average equity.
- Product of the five factors should reconcile to net income ÷ average equity
  within floating-point tolerance when all denominators are defined.

## Execution Workflow

1. Confirm 365-day convention, revenue/COGS basis, opening/closing dates, and
   whether AR is trade-only and AP is operating-only.
2. Run:
   `python .github/skills/working-capital-and-dupont-analyzer/scripts/calculator.py --input .github/skills/working-capital-and-dupont-analyzer/examples/sample_input.json`
   (from this skill folder: `python scripts/calculator.py --input examples/sample_input.json`).
3. Compare periods and reconcile DuPont product to reported ROE.

## Edge-Case Guardrails

- Reject non-finite or negative operating balances and non-positive revenue or
  COGS when days metrics are requested.
- A zero EBIT, EBT, average assets, or average equity makes the corresponding
  factor undefined; report it as unavailable instead of dividing by zero.
- Negative net income is permitted; do not force tax or interest burdens into
  an intuitive range.
- Negative equity makes conventional ROE and leverage interpretation unstable;
  flag it and do not present a normal DuPont conclusion.
- Period averages are approximations; use monthly/quarterly averages when
  seasonality makes opening/closing balances unrepresentative.

## Output Presentation Standard

Provide an executive summary with CCC trend and ROE trend. Include a Markdown
period table with DSO, DIO, DPO, CCC, and a five-step DuPont table with each
factor and calculated ROE; show any undefined factors and reconciliation gap.

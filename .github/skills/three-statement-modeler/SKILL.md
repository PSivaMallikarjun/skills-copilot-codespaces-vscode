---
name: three-statement-modeler
description: >-
  Use for integrated three-statement financial models, linked income statement,
  balance sheet and cash flow, working capital days, PP&E roll-forward, debt
  schedule, interest expense, cash flow forecasting, and balance-sheet checks.
  Trigger when asked to build or audit a forecast where net income, cash, debt,
  retained earnings, and operating balances must reconcile.
license: MIT
---

# Three-Statement Modeler

## Objective & Business Value

Project an income statement, balance sheet, and cash flow statement that link
through earnings, non-cash D&A, working capital, capex, debt flows, cash, and
retained earnings. Report an explicit balance check for the opening balance
sheet and every forecast period.

## Required Inputs

Provide `currency`, `base_revenue` (the period before the forecast), `years`,
and `opening_balance_sheet` with `cash`,
`accounts_receivable`, `inventory`, `net_ppe`, `accounts_payable`, `debt`,
`share_capital`, and `retained_earnings`. Provide assumptions:
`revenue_growth`, `ebitda_margin`, `cogs_pct_revenue`, `da_pct_revenue`,
`tax_rate`, `interest_rate`, `ar_days`, `inventory_days`, `ap_days`,
`capex_pct_revenue`, `debt_draws`, `debt_repayments`, and `dividend_payout_pct`.
Each forecast array has one value for every year in `years`.

Rates and payout percentages are decimals; days use a 365-day year. The opening
balance sheet must balance within 0.01 currency units.

## Financial Methodology & Formulas

- Revenue grows by the supplied annual growth rate. COGS, EBITDA, D&A, and capex
  use the supplied revenue percentages.
- EBIT = EBITDA − D&A; interest = opening-period debt × interest rate; taxes =
  max(0, EBIT − interest) × tax rate; net income = EBIT − interest − taxes.
- Ending AR = revenue × AR days ÷ 365; inventory and AP use COGS × respective
  days ÷ 365.
- Net working capital = AR + inventory − AP. CFO = net income + D&A − change in
  AR − change in inventory + change in AP.
- Net PP&E = opening PP&E + capex − D&A. Debt = opening debt + draws − repayments.
- Cash flow = CFO − capex + debt draws − debt repayments − dividends. Dividends
  equal max(0, net income) × payout ratio.
- Retained earnings = opening retained earnings + net income − dividends.
- Balance check = total assets − total liabilities − total equity; each period
  should reconcile to zero within rounding tolerance.

## Execution Workflow

1. Confirm opening balance-sheet date and balance, forecast years, working-capital
   day conventions, and debt-flow assumptions.
2. Run:
   `python .github/skills/three-statement-modeler/scripts/calculator.py --input .github/skills/three-statement-modeler/examples/sample_input.json`
   (from this skill folder: `python scripts/calculator.py --input examples/sample_input.json`).
3. Reconcile income, cash, debt, and equity links; investigate any balance-check
   variance before interpreting the forecast.

## Edge-Case Guardrails

- Reject non-finite inputs, array-length mismatches, growth below −100%, invalid
  percentage assumptions, negative operating balances, and an unbalanced opening
  balance sheet.
- Repayments cannot exceed available debt; PP&E cannot become negative.
- Negative net income and cash are surfaced. Taxes do not create a modeled tax
  benefit when pre-tax income is negative.
- A negative closing cash balance signals a funding shortfall; do not silently
  add debt or a revolver.
- This is a compact operating model, not a substitute for complete accounting
  policies, lease accounting, or a full debt waterfall.

## Output Presentation Standard

Start with an executive summary and the maximum absolute balance-check variance.
Provide Markdown annual tables for the income statement, cash flow, and balance
sheet/debt schedule. Include assets, liabilities, equity, cash, debt, and
balance-check values for every modeled year.

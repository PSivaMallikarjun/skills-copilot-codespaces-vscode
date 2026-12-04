---
name: lbo-deal-structurer
description: >-
  Use for leveraged buyout structuring, LBO operating models, debt tranches,
  mandatory amortization, cash sweep, entry and exit multiples, sponsor equity,
  MOIC, and IRR. Trigger when asked to structure a buyout, forecast debt paydown,
  compare exit-year returns, or stress-test sponsor returns from operating cash
  flows in a consistent currency and unit.
license: MIT
---

# LBO Deal Structurer

## Objective & Business Value

Translate an entry price, tranche-level debt structure, operating forecast, and
exit multiple into transparent annual leverage and sponsor-return outcomes.
Highlight liquidity shortfalls rather than assuming unmodeled financing.

## Required Inputs

JSON fields: `currency`; `entry_enterprise_value`, `transaction_fees`,
`initial_cash`, `minimum_cash`, `entry_ebitda`, `exit_multiple`, `tax_rate`,
`cash_sweep_pct`; arrays `ebitda_growth_rates`, `capex`, `da`, and
`change_nwc` of equal length; and `debt_tranches`, each with `name`, `amount`,
`cash_interest_rate`, `mandatory_amortization_pct`, and `priority`.

Rates are decimals. Forecast arrays represent one value per year. Cash flows and
debt may be stressed, but transaction sources must leave positive sponsor equity.

## Financial Methodology & Formulas

- Sponsor equity at close = entry enterprise value + transaction fees − funded
  debt.
- Annual cash interest = opening tranche balance × tranche cash-interest rate.
  Interest is based on opening debt to avoid a circular average-debt calculation.
- Cash taxes = max(0, EBITDA − D&A − cash interest) × tax rate.
- Cash available before debt repayment = opening cash + EBITDA − cash interest −
  cash taxes − capex − change in NWC.
- Pay mandatory amortization from available cash, then sweep the selected share
  of cash above minimum cash to debt in ascending `priority` order.
- Exit enterprise value = exit EBITDA × exit EV/EBITDA. Sponsor proceeds =
  max(0, exit EV − closing debt + closing cash). MOIC = proceeds ÷ sponsor equity;
  annualized IRR = MOIC^(1/holding years) − 1.

## Execution Workflow

1. Confirm transaction uses/sources, forecast horizon, debt terms, and exit
   convention.
2. Verify each forecast array length equals the number of years and tranche
   priorities are deliberate.
3. Run:
   `python .github/skills/lbo-deal-structurer/scripts/calculator.py --input .github/skills/lbo-deal-structurer/examples/sample_input.json`
   (from this skill folder: `python scripts/calculator.py --input examples/sample_input.json`).
4. Review the annual debt/cash schedule and compare every exit-year return.

## Edge-Case Guardrails

- Reject negative entry fees, invalid tax/sweep rates, malformed arrays, and
  non-positive sponsor equity.
- Do not sweep below minimum cash; unpaid mandatory amortization, negative cash,
  or operating cash deficits must be shown explicitly.
- Negative EBITDA growth and negative change in NWC are allowed; negative capex
  or D&A are not.
- The model has no revolver, refinancing, management rollover, or interim
  distributions unless separately modeled; do not imply otherwise.
- Exit proceeds are floored at zero and do not represent a full debt legal
  waterfall.

## Output Presentation Standard

Give an executive summary with entry EV, sponsor equity, exit multiple, and
returns. Include a Markdown annual schedule for EBITDA, interest, cash taxes,
FCF, mandatory repayment, sweep, closing debt/cash, and a return table by exit
year with MOIC and IRR. Flag liquidity deficits and assumptions.

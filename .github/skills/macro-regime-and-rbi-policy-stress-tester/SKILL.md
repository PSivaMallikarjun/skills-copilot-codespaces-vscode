---
name: macro-regime-and-rbi-policy-stress-tester
description: >-
  Use for macroeconomic scenario analysis, RBI repo-rate shocks, Indian
  inflation stress, USD/INR currency shocks, portfolio duration sensitivity,
  floating-rate debt costs, liability repricing, and net-worth stress tests.
license: MIT
---

# Macro Regime and RBI Policy Stress Tester

## Objective & Business Value

Estimate first-order portfolio and debt impacts under explicit policy-rate,
inflation, and FX scenarios, distinguishing asset P&L, liability value changes,
and annual floating-rate interest expense.

## Required Inputs

Supply `currency`, non-empty `assets` and `liabilities`, and named `scenarios`.
Asset positions require `market_value`; liabilities require `balance`.
Positions may specify non-negative `modified_duration`, signed
`inflation_sensitivity`, and signed `fx_exposure` (all default to zero).
Liabilities also accept `debt_type` (`fixed`/`floating`) and
`floating_rate_beta`. Each scenario requires `rbi_rate_change_bps`,
`inflation_change_pct`, and `fx_change_pct`.

## Financial Methodology & Formulas

- Rate shock decimal = basis-point shock / 10,000. First-order price impact =
  `-market value × modified duration × rate shock`.
- Inflation impact = position amount × inflation sensitivity × inflation
  change decimal. FX impact = signed FX exposure × FX change decimal.
- Net-worth change = asset P&L − liability market-value change.
- Annual floating debt interest expense change =
  `balance × floating_rate_beta × rate shock`; fixed debt contributes zero.

## Execution Workflow

1. Confirm exposure signs, duration conventions, inflation beta units, FX
   quotation direction, and whether rates are parallel shifts.
2. Run:
   `python .github/skills/macro-regime-and-rbi-policy-stress-tester/scripts/calculator.py --input .github/skills/macro-regime-and-rbi-policy-stress-tester/examples/sample_input.json`
3. Rank scenarios by net-worth impact and annual interest expense impact;
   investigate concentration and second-order effects separately.

## Edge-Case Guardrails

- Reject missing/invalid scenarios, non-finite amounts, negative position
  values/durations, and invalid debt types.
- FX exposure is signed in base-currency units; clearly confirm its direction
  before interpreting results.
- Results use linear first-order sensitivities, not full revaluation, dynamic
  cash flows, correlation, or a forecast of RBI decisions.
- Interest expense changes are annualized run-rate estimates, not a complete
  debt-service or liquidity forecast.

## Output Presentation Standard

Start with baseline asset value, liability value, and net worth. Include a
scenario Markdown table for asset P&L, liability value change, net-worth change,
and annual interest expense change, with currency units and model limitations.

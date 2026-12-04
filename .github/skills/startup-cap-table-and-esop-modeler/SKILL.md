---
name: startup-cap-table-and-esop-modeler
description: >-
  Use for startup cap tables, founder dilution, ESOP option-pool top-ups,
  Seed-to-Series-C financing, SAFE and CCD conversion, valuation caps, discounts,
  post-money ownership, and liquidation preference waterfalls. Trigger when
  asked to model a venture round, convertible security conversion, fully diluted
  ownership, or exit proceeds by shareholder class.
license: MIT
---

# Startup Cap Table & ESOP Modeler

## Objective & Business Value

Build a fully diluted, round-by-round share ledger that makes option-pool
expansion and convertible-security dilution explicit, then compare a simple
preference waterfall with an as-converted exit case.

## Required Inputs

JSON requires `currency`, `founders` (`name`, `shares`), `existing_option_pool_shares`,
`rounds`, and `exit_values`. Each round has `name`, `pre_money_valuation`,
`investment`, optional `option_pool_target_pct`, and optional `convertibles`.
Each convertible has `name`, `instrument` (`SAFE` or `CCD`), `amount`,
`discount_pct`, optional `valuation_cap`, `interest_rate`, and `years`.

Rates are decimals except `discount_pct`, which is a percentage from 0 to less
than 100. `valuation_cap` and investment amounts use the stated currency/unit.

## Financial Methodology & Formulas

- Before each priced round, option-pool top-up shares are added to reach the
  target percentage of pre-money fully diluted shares:
  `new_pool = max(0, (target × existing_FD_shares − existing_pool_shares) ÷ (1 − target))`.
- Reference round price = pre-money valuation ÷ pre-money fully diluted shares.
- CCD conversion amount = principal × (1 + simple interest rate × elapsed years);
  SAFE amount does not accrue interest unless the input explicitly describes it
  as a CCD.
- Convertible price is the lower of reference round price × (1 − discount) and
  valuation cap ÷ pre-money fully diluted shares when a cap is supplied.
- Convertible shares = conversion amount ÷ conversion price. Priced-round shares
  = new-money investment ÷ (pre-money valuation ÷ fully diluted shares after
  pool top-up and convertible shares).
- Post-round ownership = holder shares ÷ total fully diluted shares.
- Preference-only waterfall pays aggregate 1x round investment/conversion claims
  pari passu; any surplus goes to common. Also show a separate as-converted
  pro-rata case at each supplied exit value.

## Execution Workflow

1. Confirm share units, valuation currency, SAFE/CCD terms, discount/cap basis,
   option-pool target convention, and liquidation preference assumptions.
2. Run:
   `python .github/skills/startup-cap-table-and-esop-modeler/scripts/calculator.py --input .github/skills/startup-cap-table-and-esop-modeler/examples/sample_input.json`
   (from this skill folder: `python scripts/calculator.py --input examples/sample_input.json`).
3. Reconcile fully diluted shares, round share prices, ownership dilution, and
   preference versus as-converted proceeds.

## Edge-Case Guardrails

- Reject negative shares/valuations/investments, invalid discounts, caps, rates,
  or a pool target at/above 100%.
- Never divide by zero; a zero discount is valid, but a zero conversion price is
  not.
- Use simple interest only for CCDs and label the convention; this does not
  model compounding, accrued dividends, or jurisdiction-specific instruments.
- The waterfall assumes pari passu 1x non-participating preferences and reports
  preference-only and as-converted alternatives; it does not resolve legal
  conversion elections, seniority, participation, or class-specific terms.
- Fully diluted ESOP shares are assumed issued/exercised for ownership analysis;
  employee grants, vesting, and exercise proceeds are not modeled.

## Output Presentation Standard

Provide an executive summary with final fully diluted shares and ownership.
Include a Markdown cap table by founder, ESOP, and financing round; a round
schedule with price and conversion shares; and exit-value tables comparing 1x
preference-only proceeds with as-converted proceeds. State every simplification.

---
name: ma-accretion-dilution-engine
description: >-
  Use for merger and acquisition accretion/dilution, cash-stock consideration
  mix, pro forma EPS, synergies, purchase price allocation, identifiable
  intangibles, deferred tax liabilities, goodwill, acquisition debt, and new
  shares issued. Trigger when asked whether an acquisition is EPS-accretive,
  model purchase accounting, or analyze deal financing.
license: MIT
---

# M&A Accretion / Dilution Engine

## Objective & Business Value

Estimate year-one and year-two EPS impact while making financing, purchase price
allocation, synergy realization, and share issuance assumptions auditable.
Separate recurring earnings effects from one-time transaction fees.

## Required Inputs

Provide `currency`; buyer `net_income`, `shares`, `share_price`, `cash_available`,
and `cash_yield`; target `net_income`, `shares`, `share_price`, `debt`, `cash`,
and `book_equity`; `premium_pct`; `cash_pct` and `stock_pct`; `debt_interest_rate`,
`tax_rate`, `transaction_fees`, `ppe_step_up`, `ppe_useful_life`,
`identifiable_intangibles`, `intangible_useful_life`, `synergies`, and
`year1_synergy_realization_pct` / `year2_synergy_realization_pct`.

Amounts, share counts, and per-share prices must use a consistent currency and
unit convention. Percentages/rates are decimals.

## Financial Methodology & Formulas

- Target equity purchase consideration = target shares × target share price ×
  (1 + premium).
- Cash/stock consideration follows the supplied mix; cash uses available buyer
  cash first and funds the remainder with new debt. Stock consideration ÷ buyer
  share price gives new buyer shares.
- Fair value of identifiable net assets = target book equity + PPE step-up +
  identifiable intangibles − deferred tax liability. DTL = (PPE step-up +
  intangibles) × tax rate.
- Goodwill = equity consideration + assumed target net debt − fair value of
  identifiable net assets. Assumed target net debt = target debt − target cash.
- Annual incremental D&A/amortization = step-up or intangibles ÷ useful life.
- Pro forma net income includes buyer and target earnings, after-tax realized
  synergies, after-tax incremental D&A, after-tax interest on new debt, lost
  after-tax interest income on buyer cash used, and year-one after-tax fees.
- Pro forma EPS = pro forma net income ÷ (buyer shares + new shares). Accretion /
  dilution = pro forma EPS ÷ buyer standalone EPS − 1.

## Execution Workflow

1. Confirm the premium date, consideration mix, cash availability, assumed net
   debt, PPA values/lives, and synergy ramp.
2. Run:
   `python .github/skills/ma-accretion-dilution-engine/scripts/calculator.py --input .github/skills/ma-accretion-dilution-engine/examples/sample_input.json`
   (from this skill folder: `python scripts/calculator.py --input examples/sample_input.json`).
3. Reconcile purchase consideration, goodwill, new debt, issued shares, and
   standalone versus pro forma EPS.

## Edge-Case Guardrails

- Reject cash/stock percentages that do not sum to 100%, non-positive useful
  lives, invalid tax/rate inputs, and non-positive buyer share price/shares.
- Target net income may be negative. If buyer standalone EPS is zero, report
  accretion/dilution as unavailable instead of dividing by zero.
- Cash consideration above available cash creates acquisition debt; show it.
- Negative goodwill is a potential bargain-purchase indication requiring
  accounting review, not an automatic gain assumption.
- This is a simplified annual EPS model, not a complete purchase-accounting,
  tax, or regulatory opinion.

## Output Presentation Standard

Lead with year-one/year-two EPS and accretion/dilution. Show a Markdown sources
and uses / consideration table, PPA and goodwill bridge, and pro forma earnings
bridge. Distinguish recurring synergy impact from one-time fees.

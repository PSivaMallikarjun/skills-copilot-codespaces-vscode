---
name: treasury-fx-and-liquidity-hedger
description: >-
  Use for 13-week cash forecasts, liquidity runway, minimum cash headroom,
  USD/INR exposure measurement, forward hedge ratios, FX shock analysis, and
  interest-rate-swap settlement exposure. Trigger when asked to forecast short-
  term treasury cash, size a currency hedge, analyze USD/INR forward coverage,
  or stress floating-rate debt and swap settlements.
license: MIT
---

# Treasury FX & Liquidity Hedger

## Objective & Business Value

Project weekly liquidity while translating signed USD exposures into INR under
spot and forward rates. Quantify a user-selected hedge ratio and show swap
settlements separately so FX and rates are not conflated.

## Required Inputs

Use `currency` for the INR cash unit, `opening_cash_inr_crores`,
`minimum_cash_inr_crores`, exactly 13 `weekly_flows`, and `fx_shock_pct`.
Each week provides INR-crore inflows/outflows, signed USD exposure in USD
millions (receipts positive, payables negative), spot USD/INR, forward USD/INR,
and `hedge_ratio` from 0 to 1. Optional `swaps` provide INR-crore notional,
`direction` (`pay_fixed` or `receive_fixed`), fixed/floating rates, accrual
fraction, and settlement week 1–13.

## Financial Methodology & Formulas

- Weekly INR cash flow = INR inflows − INR outflows + USD exposure ×
  [hedged share × forward rate + unhedged share × spot rate] ÷ 10. USD millions
  × INR/USD ÷ 10 converts to INR crores.
- Maintain a rolling ending cash balance and compare it with the minimum cash
  threshold each week.
- FX stress replaces spot with spot × (1 + FX shock) for the unhedged share;
  forward-covered exposure remains at the supplied forward rate.
- Pay-fixed swap settlement = (floating rate − fixed rate) × notional × accrual
  fraction. Receive-fixed uses the opposite sign. Add each settlement to its
  stated week.

## Execution Workflow

1. Confirm units, sign convention, settlement dates, spot/forward quote
   direction, hedge horizon, and whether cash flows are already net of tax.
2. Run:
   `python .github/skills/treasury-fx-and-liquidity-hedger/scripts/calculator.py --input .github/skills/treasury-fx-and-liquidity-hedger/examples/sample_input.json`
   (from this skill folder: `python scripts/calculator.py --input examples/sample_input.json`).
3. Review base and FX-stress ending cash, hedge notionals, minimum-cash breach
   weeks, and swap settlements with treasury policy owners.

## Edge-Case Guardrails

- Require exactly 13 weeks, positive FX rates, hedge ratios in [0, 1], and
  finite cash-flow values.
- Signed USD exposure may be negative. Do not hedge more than the exposure or
  silently reverse the direction.
- A negative cash balance or minimum-cash breach is a funding warning, not a
  recommendation to borrow; no credit facility is assumed.
- Forward settlement is modeled at the supplied rate without collateral,
  discounting, basis, counterparty, or hedge-accounting effects.
- Swap amounts are simple-period settlements, not fair values; validate day
  count, reset, and payment conventions before execution.

## Output Presentation Standard

Lead with 13-week lowest cash and minimum-cash headroom in base and FX-stress
cases. Include a Markdown weekly forecast with INR flows, USD exposure,
hedged/unhedged amount, swap settlement, ending cash, and breach flag, plus a
swap summary table and explicit unit labels.

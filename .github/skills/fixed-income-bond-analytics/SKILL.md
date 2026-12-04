---
name: fixed-income-bond-analytics
description: >-
  Use for fixed-coupon bond valuation, yield to maturity (YTM), yield to call
  (YTC), Macaulay and modified duration, convexity, coupon cash flows, and
  exact or duration-convexity yield-shock price impacts.
license: MIT
---

# Fixed Income Bond Analytics

## Objective & Business Value

Translate a quoted bond price into yield and interest-rate risk measures, and
compare exact repricing against duration-convexity approximations.

## Required Inputs

Supply `currency`, `face_value`, `annual_coupon_rate`, `years_to_maturity`,
`market_price`, `coupon_frequency` (1, 2, 4, or 12), and `yield_shocks_bps`.
Optional `call_price` and `years_to_call` must be supplied together. Rates are
decimals, shocks are basis points, and the model assumes regular coupon dates.

## Financial Methodology & Formulas

- Price = `Σ CF_t/(1+y/f)^t`, with coupon frequency `f`; solve YTM by
  bisection over yields greater than `-f`.
- Macaulay duration = `Σ(t/f)PV(CF_t)/P`; modified duration =
  `D_M/(1+y/f)`.
- Convexity = `Σ[t(t+1)PV(CF_t)]/[f²P(1+y/f)²]`.
- Exact shock price revalues every cash flow. Approximate percentage change =
  `-D_mod Δy + 0.5 Convexity (Δy)²`, with `Δy` in decimal yield units.
- YTC replaces principal at the call date with call price while retaining the
  stated coupon schedule.

## Execution Workflow

1. Confirm coupon schedule, day-count/accrual treatment, call terms, and quote
   convention (clean versus dirty price).
2. Run:
   `python .github/skills/fixed-income-bond-analytics/scripts/calculator.py --input .github/skills/fixed-income-bond-analytics/examples/sample_input.json`
3. Compare YTM/YTC and exact/approximate repricing; explain duration limits for
   large shocks and embedded options.

## Edge-Case Guardrails

- Reject non-finite or non-positive prices/face values, invalid frequencies,
  and maturities that do not contain a whole number of coupon periods.
- Coupon rates may be zero; negative yields are supported only above the
  periodic compounding boundary.
- Yield-to-call is a simplified single-call-date calculation, not an option-
  adjusted spread or optimal exercise model.
- No accrued interest, taxes, credit spread migration, or curve repricing is
  included.

## Output Presentation Standard

Lead with market/model price, YTM, optional YTC, Macaulay/modified duration,
and convexity. Include a Markdown table of exact shocked prices and
duration-convexity estimates for each basis-point scenario.

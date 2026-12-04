---
name: capex-roi-evaluator
description: >-
  Use for capital expenditure evaluation, project NPV, IRR, multiple IRRs,
  MIRR, profitability index, discounted payback, hurdle rates, and discount-rate
  sensitivity. Trigger when asked to assess a capex business case, compare
  project cash flows, calculate investment returns, or stress-test a hurdle
  rate in a stated currency and unit.
license: MIT
---

# Capex ROI Evaluator

## Objective & Business Value

Evaluate an investment from its initial outlay and time-phased cash flows.
Present complementary return measures and make non-conventional cash-flow
patterns and hurdle-rate sensitivity visible.

## Required Inputs

JSON fields: `currency`, `initial_investment` (positive amount at time 0),
non-empty `forecast_cash_flows` (one value per year; may be negative),
`discount_rate`, `reinvestment_rate`, `hurdle_rate`, and `stress_discount_rates`.
Rates are decimals and amounts share one currency/unit.

## Financial Methodology & Formulas

- NPV = −initial investment + Σ forecast cash flowₜ ÷ (1 + discount rate)ᵗ.
- Profitability index = PV of positive future cash flows ÷ PV of all investment
  outflows (initial investment plus discounted negative future flows).
- IRR is every real rate greater than −100% that sets NPV to zero. Multiple IRRs
  are possible when cash-flow signs change more than once.
- MIRR = (FV of positive flows reinvested at the reinvestment rate ÷ PV of
  negative flows financed at the discount rate)^(1 / project life) − 1.
- Discounted payback interpolates within the first year cumulative discounted
  cash flow reaches zero.
- Stress NPV is recalculated at each supplied discount rate; NPV ≥ 0 meets the
  hurdle on a value basis.

## Execution Workflow

1. Confirm timing, forecast horizon, tax treatment, and whether cash flows are
   incremental and unlevered or equity cash flows.
2. Run:
   `python .github/skills/capex-roi-evaluator/scripts/calculator.py --input .github/skills/capex-roi-evaluator/examples/sample_input.json`
   (from this skill folder: `python scripts/calculator.py --input examples/sample_input.json`).
3. Compare NPV, IRR(s), MIRR, PI, payback, and stress cases; explain conflicts
   between metrics.

## Edge-Case Guardrails

- Reject non-finite amounts, empty forecasts, discount/reinvestment rates at or
  below −100%, and non-positive initial investment.
- Negative future cash flows are valid and included in both NPV and MIRR.
- If no positive inflow exists, MIRR/PI/IRR may be unavailable; never emit NaN
  or infinity in JSON.
- Report multiple or absent IRRs; do not silently select an attractive root.
- Discounted payback is unavailable when cumulative discounted cash flows never
  recover the initial outlay.

## Output Presentation Standard

Lead with an executive summary of NPV, IRR status, MIRR, PI, discounted payback,
and hurdle result. Include a year-by-year cash-flow/cumulative discounted
payback table and a Markdown hurdle-rate stress table.

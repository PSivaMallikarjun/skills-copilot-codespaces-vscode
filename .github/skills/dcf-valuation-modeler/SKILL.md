---
name: dcf-valuation-modeler
description: >-
  Use for discounted cash flow valuation, unlevered free cash flow, CAPM cost of
  equity, WACC, terminal value, enterprise value, and WACC-versus-terminal-growth
  sensitivity analysis. Trigger when asked to value a company or project from
  forecast cash flows, build a DCF, calculate a discount rate, or stress-test
  valuation assumptions in INR crores, USD millions, or another consistent unit.
license: MIT
---

# DCF Valuation Modeler

## Objective & Business Value

Estimate enterprise value from forecast unlevered free cash flow (UFCF) and make
the terminal-value assumptions visible. The model exposes how discount-rate and
perpetual-growth assumptions affect value instead of presenting a single point
estimate as certainty.

## Required Inputs

Provide a JSON object with:

- `currency`: a unit label, such as `INR Crores` or `USD Millions`.
- `base_year`, `base_ufcf`, and non-empty `forecast_growth_rates` (decimal rates).
- `risk_free_rate`, `beta`, `equity_risk_premium`, and `pre_tax_cost_of_debt`.
- `tax_rate`, `equity_weight`, and `debt_weight`; weights must sum to 1.
- `terminal_growth_rate`.
- Optional `sensitivity` with `wacc_bps` and `terminal_growth_bps` arrays.

Rates are decimals (`0.08` means 8%). Cash flows may be negative; growth rates
must be greater than -100%. Keep forecast cash flows and valuation units consistent.

## Financial Methodology & Formulas

- CAPM cost of equity = risk-free rate + beta × equity risk premium.
- After-tax cost of debt = pre-tax cost of debt × (1 − tax rate).
- WACC = equity weight × cost of equity + debt weight × after-tax cost of debt.
- UFCF, when building it from statements: EBIT × (1 − tax rate) + D&A − capex −
  change in net working capital. This calculator forecasts a supplied base-year
  UFCF by the supplied annual growth rates.
- Terminal value = final forecast UFCF × (1 + terminal growth) ÷ (WACC − terminal
  growth). Enterprise value is the present value of forecast UFCF plus terminal
  value, discounted at WACC.
- Sensitivity recalculates enterprise value for each WACC and terminal-growth
  offset in basis points. A cell is not meaningful when terminal growth is at
  or above WACC.

## Execution Workflow

1. Confirm the currency/unit, forecast horizon, rate convention, and whether UFCF
   is already after tax and before financing.
2. Verify weights and that terminal growth is below WACC.
3. From the repository root, run:
   `python .github/skills/dcf-valuation-modeler/scripts/calculator.py --input .github/skills/dcf-valuation-modeler/examples/sample_input.json`
   (from this skill folder, use `python scripts/calculator.py --input examples/sample_input.json`).
4. Read the script's JSON and sensitivity table; explain key assumptions, not
   just the point estimate.

## Edge-Case Guardrails

- Reject non-finite inputs, empty forecasts, invalid weights, tax rates outside
  [0, 1], and terminal growth at/above WACC.
- Negative UFCF is allowed and must remain negative through discounting.
- Do not silently substitute a zero terminal value or invent missing forecasts.
- Sensitivity cells with terminal growth at/above their WACC are reported as
  unavailable, not as a valid valuation.
- Treat beta, ERP, and growth as user assumptions; do not imply they are observed
  market facts unless the source and date are supplied.

## Output Presentation Standard

Lead with an executive summary containing currency, WACC, cost of equity,
terminal growth, present value of forecast cash flows, present value of terminal
value, and enterprise value. Include forecast UFCF by year and a Markdown 2D
sensitivity matrix with WACC rows and terminal-growth columns. State the
terminal-value share of EV and call out any negative cash flow or dominant
terminal-value dependence.

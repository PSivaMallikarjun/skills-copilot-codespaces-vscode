---
name: options-derivatives-pricer
description: >-
  Use for listed or OTC option valuation, Black-Scholes-Merton, CRR binomial
  trees, calls and puts, delta gamma theta vega rho, implied assumptions, and
  multi-leg payoff analysis. Trigger on options pricing, Greeks, hedging
  sensitivity, spreads, or expiration profit/loss requests.
license: MIT
---

# Options Derivatives Pricer

## Objective & Business Value

Provide deterministic European option valuation and risk sensitivities, with an
independent Cox-Ross-Rubinstein tree check and transparent multi-leg expiry
payoffs.

## Required Inputs

JSON fields: `currency`, `underlying_price`, `strike_price`, `risk_free_rate`,
`dividend_yield`, `volatility`, `time_to_expiry_years`, `option_type`
(`call` or `put`), and `binomial_steps`. Optional `strategy_positions` entries
have `type`, `side`, `strike`, `premium`, and positive `quantity`; optional
`strategy_spot_scenarios` gives expiration underlying prices. Rates and
volatility are decimals; premiums and spot values use the same per-share unit.

## Financial Methodology & Formulas

- BSM uses continuous compounding and dividend yield: `d1 = [ln(S/K) +
  (r-q+σ²/2)T] / (σ√T)`, `d2 = d1 - σ√T`.
- Call = `S e^-qT N(d1) - K e^-rT N(d2)`; put = `K e^-rT N(-d2) -
  S e^-qT N(-d1)`.
- Delta, gamma, theta, vega, and rho follow BSM partial derivatives. Vega and
  rho are scaled per 1 percentage-point change; theta is annual.
- The CRR tree uses `u=e^(σ√dt)`, `d=1/u`, risk-neutral probability
  `[e^((r-q)dt)-d]/(u-d)`, then discounted backward induction.
- Strategy P/L at expiry is signed quantity times intrinsic value less premium.

## Execution Workflow

1. Confirm European exercise, continuous rates/dividend yield, volatility
   convention, expiry units, and per-share contract assumptions.
2. Run:
   `python .github/skills/options-derivatives-pricer/scripts/calculator.py --input .github/skills/options-derivatives-pricer/examples/sample_input.json`
3. Compare BSM and binomial values, state the Greek scaling conventions, and
   interpret strategy payoff scenarios without implying a recommendation.

## Edge-Case Guardrails

- Reject non-finite values, non-positive spot/strike/volatility, negative time,
  invalid option labels, and tree step counts outside 1–2000.
- At expiry, return intrinsic value and zero higher-order Greeks.
- Refuse CRR parameter sets producing risk-neutral probabilities outside
  `[0,1]`; do not silently clamp tree probabilities.
- Expiration strategy P/L excludes fees, exercise costs, margin, and early
  exercise value.

## Output Presentation Standard

Lead with option type and both prices; show a Markdown table of all five Greeks
and a separate expiration-scenario P/L table. Include currency/unit labels and
the assumptions that materially limit interpretation.

---
name: monte-carlo-stochastic-simulator
description: >-
  Use for deterministic-seed Monte Carlo analysis, geometric Brownian motion
  (GBM), stochastic asset paths, forecast cash-flow uncertainty, NPV
  distributions, P10/P50/P90 percentiles, and probability-of-loss analysis.
license: MIT
---

# Monte Carlo Stochastic Simulator

## Objective & Business Value

Quantify distributional outcomes rather than a single-point forecast by
simulating GBM asset paths and uncertain annual project cash flows using a
reproducible random seed.

## Required Inputs

JSON fields: `currency`, positive `initial_value`, `annual_drift`,
non-negative `annual_volatility`, integer `years`, `steps_per_year`,
`trials` (at least 10,000), non-negative integer `seed`, `discount_rate`, and
`annual_cash_flows` with one `{ "mean": ..., "standard_deviation": ... }`
object per year. Cash-flow means may be negative.

## Financial Methodology & Formulas

- GBM evolves as `S(t+dt)=S(t) exp[(μ-σ²/2)dt + σ√dt Z]`, with independent
  standard-normal shocks and `dt=1/steps_per_year`.
- Each trial's cash-flow NPV is `Σ CF_t/(1+r)^t`, with independent normal
  cash-flow draws and year-specific means and standard deviations.
- Report P10/P50/P90, probability terminal value falls below starting value,
  and probability NPV is negative. The seed fully determines the simulation.

## Execution Workflow

1. Confirm horizon, drift/volatility units, cash-flow dependence assumptions,
   discount-rate basis, and whether normal cash flows are plausible.
2. Run:
   `python .github/skills/monte-carlo-stochastic-simulator/scripts/calculator.py --input .github/skills/monte-carlo-stochastic-simulator/examples/sample_input.json`
3. Interpret percentiles and loss probabilities as scenario distributions
   conditional on the supplied assumptions, not as confidence guarantees.

## Edge-Case Guardrails

- Reject invalid horizons, non-finite inputs, negative standard deviations,
  rates at or below -100%, and trial counts outside 10,000–1,000,000.
- Negative cash flows are valid. The GBM model is positive-valued and assumes
  constant drift/volatility and independent Gaussian increments.
- Annual cash-flow draws are independent normal variables and are not floored
  at zero; explain if that assumption is economically inappropriate.
- Report deterministic results for zero volatility or zero cash-flow standard
  deviations without claiming the underlying forecast is certain.

## Output Presentation Standard

Present trial count, seed, terminal P10/P50/P90, NPV percentiles, and
probability of negative NPV. Include annual percentile and drawdown tables with
currency units.

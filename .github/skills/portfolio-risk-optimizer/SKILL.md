---
name: portfolio-risk-optimizer
description: >-
  Use for Markowitz portfolio optimization, long-only efficient frontier,
  minimum-variance allocation, Sharpe Sortino Treynor ratios, Jensen alpha,
  beta, parametric or historical VaR, and CVaR/expected shortfall from aligned
  return histories.
license: MIT
---

# Portfolio Risk Optimizer

## Objective & Business Value

Estimate a long-only mean-variance frontier, identify its minimum-variance
portfolio, and present complementary return and tail-risk measures from
historical observations.

## Required Inputs

Provide `asset_returns` as a mapping of at least two asset names to aligned
periodic decimal-return arrays (three or more observations each), plus
`periods_per_year` and `annual_risk_free_rate`. Optional `benchmark_returns`
must align with each asset series. `confidence_level` defaults to 0.95 and
`frontier_points` defaults to 7.

## Financial Methodology & Formulas

- Annual expected return vector = sample mean × periods per year; sample
  covariance matrix is annualized by the same factor.
- Each frontier point minimizes `w'Σw` subject to `1'w=1`, `μ'w=target`, and
  `w≥0`; all active asset subsets are checked to solve this small-universe
  long-only problem.
- Sharpe = annual excess return / annual volatility. Sortino uses annualized
  downside deviation. If benchmark returns are supplied, beta, Treynor ratio,
  and annualized Jensen alpha are calculated.
- Historical VaR/CVaR are empirical quantiles and tail means of periodic
  portfolio losses. Parametric VaR/CVaR use a normal-loss assumption.

## Execution Workflow

1. Confirm return frequency, alignment, total-return treatment, risk-free
   convention, and whether short selling or transaction costs are excluded.
2. Run:
   `python .github/skills/portfolio-risk-optimizer/scripts/calculator.py --input .github/skills/portfolio-risk-optimizer/examples/sample_input.json`
3. Review frontier weights and risk ratios alongside the return history,
   concentration, and confidence level.

## Edge-Case Guardrails

- Reject misaligned, short, non-finite series, invalid confidence levels, and
  more than ten assets (the active-set method is exponential).
- Weights are long-only and sum to one; no leverage, turnover, taxes, or
  trading costs are modeled.
- Zero volatility, downside deviation, benchmark variance, or beta makes the
  affected ratio unavailable rather than infinite.
- VaR/CVaR are per observation; they are not annualized or forecasts of
  maximum loss.

## Output Presentation Standard

Start with minimum-variance annual return, volatility, and Sharpe. Include a
Markdown efficient-frontier table, asset weight table, and historical and
parametric VaR/CVaR table, clearly labeling return frequency and confidence.

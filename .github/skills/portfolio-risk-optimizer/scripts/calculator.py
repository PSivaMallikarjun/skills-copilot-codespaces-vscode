#!/usr/bin/env python3
"""Build a long-only Markowitz frontier and calculate portfolio risk metrics."""

import argparse
import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np


def finite_array(value, name, *, minimum_length=1):
    array = np.asarray(value, dtype=float)
    if array.ndim != 1 or len(array) < minimum_length or not np.all(np.isfinite(array)):
        raise ValueError(f"{name} must be a finite one-dimensional array with at least {minimum_length} values.")
    return array


def inverse_normal_cdf(p):
    a = (-39.69683028665376, 220.9460984245205, -275.9285104469687, 138.3577518672690, -30.66479806614716, 2.506628277459239)
    b = (-54.47609879822406, 161.5858368580409, -155.6989798598866, 66.80131188771972, -13.28068155288572)
    c = (-0.007784894002430293, -0.3223964580411365, -2.400758277161838, -2.549732539343734, 4.374664141464968, 2.938163982698783)
    d = (0.007784695709041462, 0.3224671290700398, 2.445134137142996, 3.754408661907416)
    low, high = 0.02425, 1 - 0.02425
    if p < low:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1)
    if p > high:
        q = math.sqrt(-2 * math.log(1 - p))
        return -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1)
    q = p - 0.5
    r = q * q
    return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1)


def solve_long_only_frontier(means, covariance, count):
    asset_count = len(means)
    if asset_count > 10:
        raise ValueError("At most 10 assets are supported for exact long-only active-set enumeration.")
    targets = np.linspace(float(np.min(means)), float(np.max(means)), count)
    rows = []
    for target in targets:
        best = None
        for mask in range(1, 1 << asset_count):
            indices = [i for i in range(asset_count) if mask & (1 << i)]
            mu = means[indices]
            cov = covariance[np.ix_(indices, indices)]
            constraints = np.vstack([np.ones(len(indices)), mu])
            rhs = np.array([1.0, target])
            if len(indices) == 1:
                weights = np.array([1.0])
                if abs(float(mu[0]) - target) > 1e-8:
                    continue
            else:
                kkt = np.block([[2.0 * cov, constraints.T], [constraints, np.zeros((2, 2))]])
                try:
                    solution = np.linalg.lstsq(kkt, np.concatenate([np.zeros(len(indices)), rhs]), rcond=None)[0]
                except np.linalg.LinAlgError:
                    continue
                weights = solution[:len(indices)]
                if np.max(np.abs(constraints @ weights - rhs)) > 1e-6:
                    continue
            if np.min(weights) < -1e-8:
                continue
            full_weights = np.zeros(asset_count)
            full_weights[indices] = np.maximum(weights, 0.0)
            full_weights /= full_weights.sum()
            variance = float(full_weights @ covariance @ full_weights)
            if best is None or variance < best[0]:
                best = (variance, full_weights)
        if best is not None:
            best_variance, weights = best
            rows.append({"target_return": float(weights @ means), "annual_volatility": math.sqrt(max(best_variance, 0.0)), "weights": {str(i): float(w) for i, w in enumerate(weights)}})
    if not rows:
        raise ValueError("Could not solve a feasible long-only frontier; inspect the return data.")
    return rows


def solve_minimum_variance(covariance):
    asset_count = covariance.shape[0]
    best = None
    for mask in range(1, 1 << asset_count):
        indices = [i for i in range(asset_count) if mask & (1 << i)]
        cov = covariance[np.ix_(indices, indices)]
        constraints = np.ones((1, len(indices)))
        if len(indices) == 1:
            weights = np.array([1.0])
        else:
            kkt = np.block([[2.0 * cov, constraints.T], [constraints, np.zeros((1, 1))]])
            try:
                solution = np.linalg.lstsq(kkt, np.concatenate([np.zeros(len(indices)), np.ones(1)]), rcond=None)[0]
            except np.linalg.LinAlgError:
                continue
            weights = solution[:len(indices)]
            if abs(float(np.sum(weights)) - 1.0) > 1e-6:
                continue
        if np.min(weights) < -1e-8:
            continue
        full_weights = np.zeros(asset_count)
        full_weights[indices] = np.maximum(weights, 0.0)
        full_weights /= full_weights.sum()
        variance = float(full_weights @ covariance @ full_weights)
        if best is None or variance < best[0]:
            best = (variance, full_weights)
    if best is None:
        raise ValueError("Could not solve the long-only minimum-variance portfolio.")
    return best[1]


def calculate(data):
    if not isinstance(data, dict):
        raise ValueError("Input must be a JSON object.")
    returns = data.get("asset_returns")
    if not isinstance(returns, dict) or len(returns) < 2:
        raise ValueError("asset_returns must map at least two asset names to return arrays.")
    names = list(returns)
    if any(not isinstance(name, str) or not name.strip() for name in names):
        raise ValueError("Asset names must be non-empty strings.")
    series = [finite_array(returns[name], f"asset_returns[{name}]", minimum_length=3) for name in names]
    if len({len(item) for item in series}) != 1:
        raise ValueError("All asset return series must have the same number of observations.")
    observations = np.column_stack(series)
    periods_per_year = data.get("periods_per_year", 12)
    frontier_points = data.get("frontier_points", 7)
    if isinstance(periods_per_year, bool) or not isinstance(periods_per_year, int) or periods_per_year < 1:
        raise ValueError("periods_per_year must be a positive integer.")
    if isinstance(frontier_points, bool) or not isinstance(frontier_points, int) or not 2 <= frontier_points <= 50:
        raise ValueError("frontier_points must be an integer from 2 to 50.")
    risk_free = data.get("annual_risk_free_rate")
    confidence = data.get("confidence_level", 0.95)
    if isinstance(risk_free, bool) or not isinstance(risk_free, (int, float)) or not math.isfinite(risk_free):
        raise ValueError("annual_risk_free_rate must be finite.")
    if isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not 0.5 < confidence < 1:
        raise ValueError("confidence_level must be between 0.5 and 1.")
    means = observations.mean(axis=0) * periods_per_year
    covariance = np.atleast_2d(np.cov(observations, rowvar=False, ddof=1)) * periods_per_year
    covariance += np.eye(len(names)) * 1e-12
    frontier_raw = solve_long_only_frontier(means, covariance, frontier_points)
    frontier = []
    for row in frontier_raw:
        frontier.append({
            "target_return": row["target_return"],
            "annual_volatility": row["annual_volatility"],
            "weights": {name: row["weights"][str(index)] for index, name in enumerate(names)},
        })
    weights = solve_minimum_variance(covariance)
    periodic_portfolio_returns = observations @ weights
    annual_return = float(periodic_portfolio_returns.mean() * periods_per_year)
    annual_volatility = float(periodic_portfolio_returns.std(ddof=1) * math.sqrt(periods_per_year))
    minimum_variance_weights = {name: float(weight) for name, weight in zip(names, weights)}
    excess = periodic_portfolio_returns - float(risk_free) / periods_per_year
    downside = np.minimum(excess, 0.0)
    sharpe = (annual_return - float(risk_free)) / annual_volatility if annual_volatility else None
    downside_deviation = float(np.sqrt(np.mean(downside**2)) * math.sqrt(periods_per_year))
    sortino = (annual_return - float(risk_free)) / downside_deviation if downside_deviation else None
    treynor = alpha = beta = None
    benchmark = data.get("benchmark_returns")
    if benchmark is not None:
        benchmark_series = finite_array(benchmark, "benchmark_returns", minimum_length=3)
        if len(benchmark_series) != len(periodic_portfolio_returns):
            raise ValueError("benchmark_returns must align with asset return observations.")
        benchmark_var = float(np.var(benchmark_series, ddof=1))
        if benchmark_var > 0:
            beta = float(np.cov(periodic_portfolio_returns, benchmark_series, ddof=1)[0, 1] / benchmark_var)
            benchmark_annual = float(benchmark_series.mean() * periods_per_year)
            alpha = annual_return - (float(risk_free) + beta * (benchmark_annual - float(risk_free)))
            treynor = (annual_return - float(risk_free)) / beta if beta != 0 else None
    losses = -periodic_portfolio_returns
    historical_var = float(np.quantile(losses, confidence))
    tail = losses[losses >= historical_var]
    historical_cvar = float(tail.mean()) if len(tail) else historical_var
    z = inverse_normal_cdf(float(confidence))
    normal_cvar = math.exp(-0.5 * z**2) / math.sqrt(2 * math.pi) / (1 - float(confidence))
    parametric_var = float(-periodic_portfolio_returns.mean() + z * periodic_portfolio_returns.std(ddof=1))
    parametric_cvar = float(-periodic_portfolio_returns.mean() + normal_cvar * periodic_portfolio_returns.std(ddof=1))
    return {
        "periods_per_year": periods_per_year,
        "observations": len(observations),
        "confidence_level": float(confidence),
        "frontier": frontier,
        "minimum_variance_portfolio": {
            "annual_return": annual_return,
            "annual_volatility": annual_volatility,
            "weights": minimum_variance_weights,
            "sharpe": sharpe,
            "sortino": sortino,
            "treynor": treynor,
            "beta": beta,
            "annualized_alpha": alpha,
        },
        "risk": {
            "historical_var_per_period": historical_var,
            "historical_cvar_per_period": historical_cvar,
            "parametric_var_per_period": parametric_var,
            "parametric_cvar_per_period": parametric_cvar,
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="Path to JSON assumptions.")
    args = parser.parse_args()
    try:
        result = calculate(json.loads(args.input.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError, TypeError, ValueError, OverflowError, np.linalg.LinAlgError) as error:
        print(f"Input/calculation error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    portfolio = result["minimum_variance_portfolio"]
    print(f"\nExecutive summary — Minimum-variance return: {portfolio['annual_return']:.2%} | Volatility: {portfolio['annual_volatility']:.2%} | Sharpe: {portfolio['sharpe'] if portfolio['sharpe'] is not None else 'n/a'}")
    print("\n| Frontier return | Annual volatility |")
    print("|---:|---:|")
    for row in result["frontier"]:
        print(f"| {row['target_return']:.2%} | {row['annual_volatility']:.2%} |")
    print("\n| Asset | Minimum-variance weight |")
    print("|---|---:|")
    for name, weight in portfolio["weights"].items():
        print(f"| {name} | {weight:.2%} |")
    print("\n| Risk measure | Loss per observation |")
    print("|---|---:|")
    for name, value in result["risk"].items():
        print(f"| {name.replace('_', ' ').title()} | {value:.4%} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Price European options and report Greeks and strategy expiration payoffs."""

import argparse
import json
import math
import sys
from pathlib import Path


def number(data, key, *, minimum=None, strict=False):
    value = data.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{key} must be a finite number.")
    if minimum is not None and (value <= minimum if strict else value < minimum):
        relation = "greater than" if strict else "at least"
        raise ValueError(f"{key} must be {relation} {minimum}.")
    return float(value)


def cdf(value):
    return 0.5 * (1.0 + math.erf(value / math.sqrt(2.0)))


def price_option(spot, strike, rate, dividend, volatility, years, option_type):
    if years == 0:
        intrinsic = max(spot - strike, 0.0) if option_type == "call" else max(strike - spot, 0.0)
        return {"price": intrinsic, "delta": 1.0 if spot > strike and option_type == "call" else -1.0 if spot < strike and option_type == "put" else 0.0, "gamma": 0.0, "theta_annual": 0.0, "vega_per_1pct": 0.0, "rho_per_1pct": 0.0}
    root_time = math.sqrt(years)
    d1 = (math.log(spot / strike) + (rate - dividend + 0.5 * volatility**2) * years) / (volatility * root_time)
    d2 = d1 - volatility * root_time
    discount_spot = math.exp(-dividend * years)
    discount_strike = math.exp(-rate * years)
    density = math.exp(-0.5 * d1**2) / math.sqrt(2.0 * math.pi)
    gamma = discount_spot * density / (spot * volatility * root_time)
    vega = spot * discount_spot * density * root_time * 0.01
    if option_type == "call":
        price = spot * discount_spot * cdf(d1) - strike * discount_strike * cdf(d2)
        delta = discount_spot * cdf(d1)
        theta = (-spot * discount_spot * density * volatility / (2 * root_time) - rate * strike * discount_strike * cdf(d2) + dividend * spot * discount_spot * cdf(d1))
        rho = strike * years * discount_strike * cdf(d2) * 0.01
    else:
        price = strike * discount_strike * cdf(-d2) - spot * discount_spot * cdf(-d1)
        delta = discount_spot * (cdf(d1) - 1.0)
        theta = (-spot * discount_spot * density * volatility / (2 * root_time) + rate * strike * discount_strike * cdf(-d2) - dividend * spot * discount_spot * cdf(-d1))
        rho = -strike * years * discount_strike * cdf(-d2) * 0.01
    return {"price": price, "delta": delta, "gamma": gamma, "theta_annual": theta, "vega_per_1pct": vega, "rho_per_1pct": rho}


def binomial_price(spot, strike, rate, dividend, volatility, years, option_type, steps):
    if years == 0:
        return max(spot - strike, 0.0) if option_type == "call" else max(strike - spot, 0.0)
    dt = years / steps
    up = math.exp(volatility * math.sqrt(dt))
    down = 1.0 / up
    probability = (math.exp((rate - dividend) * dt) - down) / (up - down)
    if not 0.0 <= probability <= 1.0:
        raise ValueError("Inputs produce an invalid risk-neutral probability for the chosen binomial steps.")
    discount = math.exp(-rate * dt)
    values = []
    for index in range(steps + 1):
        terminal = spot * up**index * down ** (steps - index)
        values.append(max(terminal - strike, 0.0) if option_type == "call" else max(strike - terminal, 0.0))
    for _ in range(steps):
        values = [discount * (probability * values[i + 1] + (1.0 - probability) * values[i]) for i in range(len(values) - 1)]
    return values[0]


def calculate(data):
    if not isinstance(data, dict):
        raise ValueError("Input must be a JSON object.")
    currency = data.get("currency")
    if not isinstance(currency, str) or not currency.strip():
        raise ValueError("currency must be a non-empty unit label.")
    spot = number(data, "underlying_price", minimum=0, strict=True)
    strike = number(data, "strike_price", minimum=0, strict=True)
    rate = number(data, "risk_free_rate")
    dividend = number(data, "dividend_yield")
    volatility = number(data, "volatility", minimum=0, strict=True)
    years = number(data, "time_to_expiry_years", minimum=0)
    option_type = data.get("option_type")
    if option_type not in {"call", "put"}:
        raise ValueError("option_type must be 'call' or 'put'.")
    steps = data.get("binomial_steps")
    if isinstance(steps, bool) or not isinstance(steps, int) or not 1 <= steps <= 2000:
        raise ValueError("binomial_steps must be an integer from 1 to 2000.")
    valuation = price_option(spot, strike, rate, dividend, volatility, years, option_type)
    tree_price = binomial_price(spot, strike, rate, dividend, volatility, years, option_type, steps)

    positions = data.get("strategy_positions", [])
    scenarios = data.get("strategy_spot_scenarios", [])
    if not isinstance(positions, list) or not isinstance(scenarios, list):
        raise ValueError("strategy_positions and strategy_spot_scenarios must be arrays.")
    normalized = []
    for index, position in enumerate(positions):
        if not isinstance(position, dict):
            raise ValueError(f"strategy_positions[{index}] must be an object.")
        kind = position.get("type")
        side = position.get("side")
        if kind not in {"call", "put"} or side not in {"long", "short"}:
            raise ValueError(f"strategy_positions[{index}] needs type call/put and side long/short.")
        p_strike = number(position, "strike", minimum=0, strict=True)
        premium = number(position, "premium", minimum=0)
        quantity = number(position, "quantity", minimum=0, strict=True)
        normalized.append({"type": kind, "side": side, "strike": p_strike, "premium": premium, "quantity": quantity})
    strategy = []
    for scenario in scenarios:
        if isinstance(scenario, bool) or not isinstance(scenario, (int, float)) or not math.isfinite(scenario) or scenario < 0:
            raise ValueError("Strategy spot scenarios must be finite and non-negative.")
        pnl = 0.0
        for position in normalized:
            intrinsic = max(scenario - position["strike"], 0.0) if position["type"] == "call" else max(position["strike"] - scenario, 0.0)
            sign = 1.0 if position["side"] == "long" else -1.0
            pnl += sign * position["quantity"] * (intrinsic - position["premium"])
        strategy.append({"underlying_at_expiry": float(scenario), "profit_loss": pnl})
    return {
        "currency": currency,
        "option_type": option_type,
        "black_scholes_merton": valuation,
        "binomial": {"steps": steps, "price": tree_price},
        "strategy_positions": normalized,
        "strategy_payoffs": strategy,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="Path to JSON assumptions.")
    args = parser.parse_args()
    try:
        result = calculate(json.loads(args.input.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError, TypeError, ValueError, OverflowError) as error:
        print(f"Input/calculation error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    greeks = result["black_scholes_merton"]
    print(f"\nExecutive summary — {result['option_type'].title()} | BSM: {greeks['price']:.4f} | Binomial: {result['binomial']['price']:.4f}")
    print("| Greek | Value |")
    print("|---|---:|")
    for key in ("delta", "gamma", "theta_annual", "vega_per_1pct", "rho_per_1pct"):
        print(f"| {key} | {greeks[key]:.6f} |")
    print("\n| Strategy expiry spot | Profit / (loss) |")
    print("|---:|---:|")
    for row in result["strategy_payoffs"]:
        print(f"| {row['underlying_at_expiry']:,.2f} | {row['profit_loss']:,.2f} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

---
name: finops-and-ai-roi-business-case-builder
description: >-
  Use for cloud and GenAI FinOps, inference-token cost estimates, cloud TCO,
  AI productivity ROI, FTE capacity savings, payback, NPV, and CFO business
  cases. Trigger when asked to price model inference, evaluate an AI deployment,
  compare automation cost with labor capacity, or prepare a quantified
  enterprise AI investment case without paid APIs.
license: MIT
---

# FinOps & AI ROI Business Case Builder

## Objective & Business Value

Build a transparent total-cost and productivity-value case for an AI workload.
Separate theoretical hours released from cashable benefits, expose token and
cloud unit costs, and show multi-year economics.

## Required Inputs

Provide `currency`, monthly `requests`, `input_tokens_per_request`,
`output_tokens_per_request`, `input_price_per_million_tokens`,
`output_price_per_million_tokens`, monthly `cloud_fixed_cost`,
`cloud_variable_cost`, annual `support_cost`, one-time `implementation_cost`,
`analysis_years`, `discount_rate`, `tasks_per_month`, `hours_per_task`,
`time_saved_pct`, `adoption_rate`, `loaded_hourly_cost`, and
`cash_realization_pct`. Rates are decimals.

## Financial Methodology & Formulas

- Monthly inference cost = requests × (input tokens × input price + output
  tokens × output price) ÷ 1,000,000.
- Annual recurring TCO = 12 × (inference + fixed cloud + variable cloud) +
  annual support cost. Year-one TCO adds one-time implementation cost.
- Annual capacity released = tasks/month × hours/task × time saved × adoption × 12.
- Gross productivity value = capacity hours × loaded hourly cost. Realized
  benefit = gross productivity value × cash realization percentage.
- Annual net benefit = realized benefit − recurring TCO. NPV discounts annual
  net benefits and subtracts implementation cost at time 0.
- ROI = (benefits − total costs) ÷ total costs. Payback is implementation cost
  divided by positive monthly net benefit after recurring costs.
- Adoption sensitivity recalculates net benefit at supplied adoption rates.

## Execution Workflow

1. Confirm model-specific token pricing, request volume, cloud cost scope,
   adoption, time saved, and whether capacity can actually be monetized.
2. Run:
   `python .github/skills/finops-and-ai-roi-business-case-builder/scripts/calculator.py --input .github/skills/finops-and-ai-roi-business-case-builder/examples/sample_input.json`
   (from this skill folder: `python scripts/calculator.py --input examples/sample_input.json`).
3. Reconcile token cost to provider pricing inputs and separate capacity release
   from realized cash savings in the CFO narrative.

## Edge-Case Guardrails

- Reject negative usage/cost inputs, invalid rates, non-positive horizon, or
  discount rates at/below −100%.
- A zero token price may be valid for a local model; do not assume it eliminates
  hosting, hardware, support, or opportunity cost.
- If realized benefit does not exceed recurring costs, report payback as
  unavailable; never divide by zero or claim positive ROI from capacity hours
  that are not cashable.
- Token costs exclude retries, context growth, caching, batching, taxes, and
  provider tier discounts unless supplied.
- This is a deterministic business-case model, not an assurance of productivity,
  service quality, regulatory compliance, or job elimination.

## Output Presentation Standard

Lead with an executive summary including annualized TCO, realized benefit,
three-year (or supplied horizon) NPV, ROI, and payback. Include a Markdown cost
build, capacity-value bridge, annual cash-flow table, and adoption sensitivity;
label gross capacity separately from cashable benefit.

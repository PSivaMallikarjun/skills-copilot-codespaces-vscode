---
name: operations-research-capital-allocator
description: >-
  Use for capital rationing, project portfolio selection, budget-constrained
  NPV maximization, linear programming (LP), mixed-integer linear programming
  (MILP), mutually exclusive projects, and fractional versus all-or-nothing
  investment decisions using SciPy.
license: MIT
---

# Operations Research Capital Allocator

## Objective & Business Value

Compare fractional LP allocations with a practical binary project selection
under a finite capital budget and optional mutually exclusive project groups.

## Required Inputs

Provide `currency`, non-negative `budget`, and a `projects` array with unique
`name`, positive `capital_cost`, and finite `npv`. Optional
`mutually_exclusive_groups` are arrays of two or more project names; at most
one project in each group can be selected.

## Financial Methodology & Formulas

- Continuous LP maximizes `Σ NPV_i x_i` subject to `Σ cost_i x_i ≤ budget`,
  group-exclusivity constraints, and `0≤x_i≤1`.
- Binary MILP uses the same objective and constraints with `x_i∈{0,1}`.
- SciPy HiGHS solvers report each project's allocated capital and NPV
  contribution, total capital deployed, and total portfolio NPV.
- NPV inputs are assumed comparable and already discounted to a common date;
  no project dependencies or multi-period budgets are inferred.

## Execution Workflow

1. Confirm currency, budget period, NPV valuation date, indivisibility, and
   mutually exclusive choices.
2. Install project dependencies with `python -m pip install -r requirements.txt`.
3. Run:
   `python .github/skills/operations-research-capital-allocator/scripts/calculator.py --input .github/skills/operations-research-capital-allocator/examples/sample_input.json`
4. Compare the fractional upper bound with the implementable binary solution
   and explain why they differ.

## Edge-Case Guardrails

- Reject non-finite data, duplicate names, unknown group members, zero/negative
  project cost, and empty project sets.
- Negative NPV projects are allowed and normally remain unselected; a zero-
  investment portfolio is feasible when it maximizes NPV.
- Solver failures are surfaced as errors; never substitute a greedy result.
- Results do not model execution risk, dependencies, taxes, or capital
  requirements beyond the supplied constraints.

## Output Presentation Standard

Lead with continuous and binary objective values and budget utilization. Include
a Markdown project table showing LP fraction, LP NPV, binary selection, and
binary NPV contribution.

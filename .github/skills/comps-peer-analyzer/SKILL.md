---
name: comps-peer-analyzer
description: >-
  Use for public-company comparable valuation, trading comps, peer multiples,
  EV/EBITDA, EV/Sales, P/E, P/B, quartiles, median multiples, and implied
  valuation ranges. Trigger when asked to select or analyze peer-company
  multiples, benchmark a target, or derive enterprise/equity value ranges from
  comparable companies in a consistent currency and unit.
license: MIT
---

# Comps Peer Analyzer

## Objective & Business Value

Benchmark a target against supplied peers using common trading multiples, show
the distribution rather than cherry-picking a single peer, and translate
quartile multiples into explicit target valuation ranges.

## Required Inputs

Provide JSON with `currency`, `target`, and at least two `peers`. Target and peer
records contain `enterprise_value`, `market_cap`, `revenue`, `ebitda`,
`net_income`, and `book_equity`; target also contains `net_debt`. Use a consistent
currency/unit and valuation date. `net_debt` is debt less cash and may be negative.

## Financial Methodology & Formulas

- EV/EBITDA = enterprise value ÷ EBITDA; EV/Sales = enterprise value ÷ revenue.
- P/E = market capitalization ÷ net income; P/B = market capitalization ÷ book
  equity.
- For each multiple, report Q1, median, Q3, and peer count using linear
  interpolated quartiles. Peers with a non-positive denominator or value are
  excluded for that multiple only.
- EV-multiple implied EV = target EBITDA or revenue × peer multiple. Implied
  equity value = implied EV − target net debt.
- Equity-multiple implied equity value = target net income or book equity × peer
  multiple; implied EV = implied equity value + target net debt.

## Execution Workflow

1. Confirm peer set, currency, valuation date, accounting basis, and target
   operating metrics.
2. Review exclusions and ensure no denominator sign or unit mismatch.
3. Run:
   `python .github/skills/comps-peer-analyzer/scripts/calculator.py --input .github/skills/comps-peer-analyzer/examples/sample_input.json`
   (from this skill folder: `python scripts/calculator.py --input examples/sample_input.json`).
4. Present quartiles and implied values; explain why peers may deserve a premium
   or discount only when evidence is supplied.

## Edge-Case Guardrails

- Exclude and disclose peers with non-positive denominators for the affected
  multiple; never divide by zero or conceal exclusions.
- Fewer than two valid observations produces an insufficient-sample status and
  no implied range for that multiple.
- Negative target operating metrics do not produce a misleading positive range.
- Keep EV multiples paired with enterprise value and equity multiples paired
  with market capitalization.
- Quartiles are descriptive, not confidence intervals; peer selection and
  accounting differences remain analyst judgments.

## Output Presentation Standard

Start with an executive summary and the target's currency/unit. Provide a
Markdown table with metric, peer count, Q1, median, Q3, and implied low/median/high
values. List excluded peers per metric and distinguish implied EV from implied
equity value.

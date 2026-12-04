---
name: forensic-earnings-quality-detector
description: >-
  Use for earnings-quality screening, Beneish M-Score manipulation indicators,
  Piotroski F-Score financial strength, Sloan accrual ratio, CFO-versus-net-
  income analysis, and two-year forensic financial statement comparisons.
license: MIT
---

# Forensic Earnings Quality Detector

## Objective & Business Value

Surface accounting-quality indicators across two comparable fiscal years using
three transparent screens; treat flags as prompts for investigation, not proof
of manipulation.

## Required Inputs

Provide `currency` and `prior_year` and `current_year` objects with
`receivables`, `sales`, `gross_profit`, `current_assets`, `net_ppe`,
`depreciation`, `selling_general_admin`, `total_assets`, `total_liabilities`,
`net_income`, `operating_cash_flow`, `long_term_debt`, `current_liabilities`,
and `shares_outstanding`. Use consistent accounting policies and units.

## Financial Methodology & Formulas

- Beneish M-Score =
  `−4.84 + .920 DSRI + .528 GMI + .404 AQI + .892 SGI + .115 DEPI − .172
  SGAI + 4.679 TATA − .327 LVGI`; screen flag when score exceeds −1.78.
- Piotroski F-Score sums nine binary criteria: positive ROA, positive CFO,
  improving ROA, CFO above net income, declining leverage, improving current
  ratio, no share issuance, improving gross margin, and improving asset
  turnover.
- Sloan accrual ratio = `(net income − operating cash flow) / average total
  assets`; the absolute-value screen flag is 10%.

## Execution Workflow

1. Align fiscal years and accounting classifications; verify cash-flow and
   receivables data against audited statements and notes.
2. Run:
   `python .github/skills/forensic-earnings-quality-detector/scripts/calculator.py --input .github/skills/forensic-earnings-quality-detector/examples/sample_input.json`
3. Explain the drivers behind each score and request source-document review for
   any flag.

## Edge-Case Guardrails

- Reject invalid non-finite data and non-positive sales/assets/shares; flag
  undefined component ratios rather than fabricating a composite score.
- The −1.78 Beneish threshold is a historical screening convention, not a
  calibrated probability of fraud or a finding of misconduct.
- Piotroski criteria are binary and sector-sensitive; disclose the exact
  criteria and periods used.
- A high absolute Sloan ratio is a screen, not proof of earnings
  manipulation; inspect working capital and non-cash items.

## Output Presentation Standard

Present Beneish score and threshold, Piotroski score out of 9 with a criterion
table, and Sloan ratio/flag. Include a concise executive interpretation,
currency/unit label, and explicit limitations.

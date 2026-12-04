---
name: indian-corporate-tax-and-gst-modeler
description: >-
  Use for Indian corporate tax scenario comparisons under Section 115BAA,
  normal tax and MAT, Companies Act versus Income Tax Act deferred-tax
  temporary differences, GST input tax credit, and GST ITC working-capital
  funding cost.
license: MIT
---

# Indian Corporate Tax and GST Modeler

## Objective & Business Value

Compare user-supplied corporate tax cases, estimate gross deferred tax
balances from temporary differences, and quantify GST input-credit cash
funding drag using explicit assumptions.

## Required Inputs

Provide `currency`; `tax_rates` for Section 115BAA, normal regime, MAT,
surcharge, cess, and deferred tax; `taxable_income` for post-115BAA taxable
income, normal-regime taxable income, and adjusted book profit for MAT.
`temporary_differences` contains a `classification` (`asset` or `liability`),
Companies Act carrying amount, and Income Tax Act tax base. `gst` contains
annual taxable sales/purchases, output/input rates, eligible ITC percentage,
lag days, and working-capital rate.

## Financial Methodology & Formulas

- Tax scenarios apply user-supplied base rate × `(1+surcharge) × (1+cess)`.
  Section 115BAA tax is compared with normal tax and the MAT floor under the
  legacy regime.
- For assets, taxable difference = carrying amount − tax base; for liabilities,
  the sign is reversed. Positive differences create modeled DTL and negative
  differences modeled DTA, each multiplied by the supplied deferred tax rate.
- Annual eligible ITC = taxable purchases × input GST rate × eligible share.
  Average blocked ITC = eligible ITC × lag days / 365; funding cost =
  blocked ITC × annual working-capital rate.

## Execution Workflow

1. Confirm tax election eligibility, deductions/add-backs, surcharge band,
   MAT adjustments/credit, deferred-tax recognition, GST eligibility, and
   actual credit-release timing with qualified Indian tax advisers.
2. Run:
   `python .github/skills/indian-corporate-tax-and-gst-modeler/scripts/calculator.py --input .github/skills/indian-corporate-tax-and-gst-modeler/examples/sample_input.json`
3. Reconcile model bases to filed returns and financial statements; document
   rate year and statutory assumptions.

## Edge-Case Guardrails

- All tax rates and taxable bases are explicit inputs; statutory values can
  change and are not inferred from company type.
- MAT, tax credits, loss carryforwards, deferred-tax recognition thresholds,
  GST exemptions, blocked credits, and place-of-supply rules are simplified or
  omitted unless explicitly modeled.
- A computed DTA is not evidence that recognition criteria are met.
- Outputs are scenario estimates, not tax or legal advice.

## Output Presentation Standard

Show 115BAA, normal-regime, and MAT amounts in a comparison table, gross DTA/DTL
balances, net deferred-tax position, and GST cash/blocked-credit/funding-cost
table. Label currency, rates, and simplifications.

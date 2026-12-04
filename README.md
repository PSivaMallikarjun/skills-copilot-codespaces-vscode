<header>

# Institutional Finance Agent Skills

Portable GitHub Copilot Agent Skills for valuation, M&A, FP&A, quantitative
finance, credit, audit, and Indian regulatory workflows. All four batches are
implemented with runnable deterministic calculators and sample inputs.

</header>

## Install and run

These are workspace-scoped Agent Skills. Open this repository in VS Code with
Copilot Agent Mode enabled, or copy any complete skill folder into the target
workspace's `.github/skills/` directory. Keep each skill's `SKILL.md`, `scripts/`,
and `examples/` together. The agent should read the skill instructions before
running its deterministic calculator.

Install the numerical dependencies in the active project environment:

```powershell
python -m pip install -r requirements.txt
```

Run a skill sample from the repository root:

```powershell
python .github/skills/dcf-valuation-modeler/scripts/calculator.py --input .github/skills/dcf-valuation-modeler/examples/sample_input.json
```

Each calculator prints a JSON result followed by a Markdown summary table.
Calculations are deterministic and make no paid-API calls. Financial outputs
are analytical aids, not investment, tax, legal, or accounting advice; validate
assumptions, source data, and jurisdiction-specific treatment before use.

## Skill catalog

### Batch 1 — Valuation & M&A (implemented)

| Skill | Capability |
|---|---|
| [dcf-valuation-modeler](.github/skills/dcf-valuation-modeler/SKILL.md) | Unlevered FCF, CAPM/WACC, terminal value, and WACC/growth sensitivity |
| [comps-peer-analyzer](.github/skills/comps-peer-analyzer/SKILL.md) | EV/EBITDA, EV/Sales, P/E, P/B quartiles and implied valuation ranges |
| [lbo-deal-structurer](.github/skills/lbo-deal-structurer/SKILL.md) | Debt tranches, mandatory amortization, cash sweep, sponsor IRR/MOIC |
| [ma-accretion-dilution-engine](.github/skills/ma-accretion-dilution-engine/SKILL.md) | Cash/stock funding, PPA/goodwill, synergies, pro-forma EPS |
| [startup-cap-table-and-esop-modeler](.github/skills/startup-cap-table-and-esop-modeler/SKILL.md) | Seed-to-Series C dilution, SAFE/CCD conversion, exit waterfalls |
| [three-statement-modeler](.github/skills/three-statement-modeler/SKILL.md) | Linked income statement, balance sheet, cash flow, debt, and balance checks |

### Batch 2 — Corporate FP&A, Treasury & FinOps (implemented)

| Skill | Capability |
|---|---|
| [capex-roi-evaluator](.github/skills/capex-roi-evaluator/SKILL.md) | NPV, IRR, MIRR, profitability index, discounted payback, hurdle stress test |
| [variance-commentary-writer](.github/skills/variance-commentary-writer/SKILL.md) | Price/volume/mix/FX bridge and board-ready MD&A |
| [working-capital-and-dupont-analyzer](.github/skills/working-capital-and-dupont-analyzer/SKILL.md) | DSO, DPO, DIO, cash conversion cycle, five-step DuPont ROE |
| [treasury-fx-and-liquidity-hedger](.github/skills/treasury-fx-and-liquidity-hedger/SKILL.md) | 13-week cash forecast, USD/INR forwards, interest-rate exposure |
| [saas-and-unit-economics-profiler](.github/skills/saas-and-unit-economics-profiler/SKILL.md) | LTV/CAC, payback, NDR, Rule of 40, burn multiple |
| [finops-and-ai-roi-business-case-builder](.github/skills/finops-and-ai-roi-business-case-builder/SKILL.md) | Cloud/GenAI TCO, productivity ROI, CFO business case |

### Batch 3 — Quant, Derivatives, Fixed Income & OR (implemented)

| Skill | Capability |
|---|---|
| [options-derivatives-pricer](.github/skills/options-derivatives-pricer/SKILL.md) | Black-Scholes-Merton, binomial pricing, Greeks, strategy payoffs |
| [portfolio-risk-optimizer](.github/skills/portfolio-risk-optimizer/SKILL.md) | Efficient frontier, risk-adjusted returns, VaR/CVaR |
| [monte-carlo-stochastic-simulator](.github/skills/monte-carlo-stochastic-simulator/SKILL.md) | 10,000-trial GBM/cash-flow simulation and percentiles |
| [fixed-income-bond-analytics](.github/skills/fixed-income-bond-analytics/SKILL.md) | Yield, duration, convexity, yield-shock impact |
| [operations-research-capital-allocator](.github/skills/operations-research-capital-allocator/SKILL.md) | Linear and mixed-integer capital allocation |
| [macro-regime-and-rbi-policy-stress-tester](.github/skills/macro-regime-and-rbi-policy-stress-tester/SKILL.md) | Portfolio/debt stress under RBI, inflation, and FX shocks |

### Batch 4 — Forensic, Credit, Audit & Indian Regulatory (implemented)

| Skill | Capability |
|---|---|
| [credit-risk-and-covenant-scorer](.github/skills/credit-risk-and-covenant-scorer/SKILL.md) | DSCR, leverage, Altman Z-Score, covenant headroom |
| [forensic-earnings-quality-detector](.github/skills/forensic-earnings-quality-detector/SKILL.md) | Beneish M-Score, Piotroski F-Score, Sloan accruals |
| [financial-model-auditor-and-cleaner](.github/skills/financial-model-auditor-and-cleaner/SKILL.md) | CSV/Excel hygiene, subtotal and balance-sheet checks |
| [esg-and-green-finance-scorer](.github/skills/esg-and-green-finance-scorer/SKILL.md) | Sustainability-linked KPIs, carbon-adjusted EBITDA, green bonds |
| [indian-corporate-tax-and-gst-modeler](.github/skills/indian-corporate-tax-and-gst-modeler/SKILL.md) | 115BAA/MAT, deferred tax, GST ITC working-capital drag |
| [sebi-lodr-and-disclosure-auditor](.github/skills/sebi-lodr-and-disclosure-auditor/SKILL.md) | SEBI LODR and related-party disclosure checklist |

## Validation

All implemented calculator samples and focused formula/edge-case checks can be run with:

```powershell
python -m unittest discover -s tests -v
```

The catalog lists all 24 implemented skills. Each folder includes its skill
guide, calculator, and sample input.

---

<header>

<!--
  <<< Author notes: Course header >>>
  Read <https://skills.github.com/quickstart> for more information about how to build courses using this template.
  Include a 1280×640 image, course name in sentence case, and a concise description in emphasis.
  In your repository settings: enable template repository, add your 1280×640 social image, auto delete head branches.
  Next to "About", add description & tags; disable releases, packages, & environments.
  Add your open source license, GitHub uses the MIT license.
-->

# Code with GitHub Copilot

_GitHub Copilot can help you code by offering autocomplete-style suggestions right in VS Code and Codespaces._

</header>

<!--
  <<< Author notes: Step 1 >>>
  Choose 3-5 steps for your course.
  The first step is always the hardest, so pick something easy!
  Link to docs.github.com for further explanations.
  Encourage users to open new tabs for steps!
-->

## Step 1: Leverage Codespaces with VS Code for Copilot

_Welcome to "Develop With AI Powered Code Suggestions Using GitHub Copilot and VS Code"! :wave:_

GitHub Copilot is an AI pair programmer that helps you write code faster and with less work. It draws context from comments and code to suggest individual lines and whole functions instantly. GitHub Copilot is powered by OpenAI Codex, a generative pretrained language model created by OpenAI.

**Copilot works with many code editors including VS Code, Visual Studio, JetBrains IDE, and Neovim.**

Additionally, GitHub Copilot is trained on all languages that appear in public repositories. For each language, the quality of suggestions you receive may depend on the volume and diversity of training data for that language.

Using Copilot inside a Codespace shows just how easy it is to get up and running with GitHub's suite of [Collaborative Coding](https://github.com/features#features-collaboration) tools.

> **Note**
> This skills exercise will focus on leveraging GitHub Codespace. It is recommended that you complete the GitHub skill, [Codespaces](https://github.com/skills/code-with-codespaces), before moving forward with this exercise.

### :keyboard: Activity: Enable Copilot inside a Codespace

**We recommend opening another browser tab to work through the following activities so you can keep these instructions open for reference.**

Before you open up a codespace on a repository, you can create a development container and define specific extensions or configurations that will be used or installed in your codespace. Let's create this development container and add copilot to the list of extensions.

1. Navigating back to your **Code** tab of your repository, click the **Add file** drop-down button, and then click `Create new file`.
1. Type or paste the following in the empty text field prompt to name your file.
   ```
   .devcontainer/devcontainer.json
   ```
1. In the body of the new **.devcontainer/devcontainer.json** file, add the following content:
   ```
   {
       // Name this configuration
       "name": "Codespace for Skills!",
       "customizations": {
           "vscode": {
               "extensions": [
                   "GitHub.copilot"
               ]
           }
       }
   }
   ```
1. Select the option to **Commit directly to the `main` branch**, and then click the **Commit new file** button.
1. Navigate back to the home page of your repository by clicking the **Code** tab located at the top left of the screen.
1. Click the **Code** button located in the middle of the page.
1. Click the **Codespaces** tab on the box that pops up.
1. Click the **Create codespace on main** button.

   **Wait about 2 minutes for the codespace to spin itself up.**

1. Verify your codespace is running. The browser should contain a VS Code web-based editor and a terminal should be present such as the below:
   ![Screen Shot 2023-03-09 at 9 09 07 AM](https://user-images.githubusercontent.com/26442605/224102962-d0222578-3f10-4566-856d-8d59f28fcf2e.png)
1. The `copilot` extension should show up in the VS Code extension list. Click the extensions sidebar tab. You should see the following:
   ![Screen Shot 2023-03-09 at 9 04 13 AM](https://user-images.githubusercontent.com/26442605/224102514-7d6d2f51-f435-401d-a529-7bae3ae3e511.png)

**Wait about 60 seconds then refresh your repository landing page for the next step.**

<footer>

<!--
  <<< Author notes: Footer >>>
  Add a link to get support, GitHub status page, code of conduct, license link.
-->

---

Get help: [Post in our discussion board](https://github.com/orgs/skills/discussions/categories/code-with-copilot) &bull; [Review the GitHub status page](https://www.githubstatus.com/)

&copy; 2023 GitHub &bull; [Code of Conduct](https://www.contributor-covenant.org/version/2/1/code_of_conduct/code_of_conduct.md) &bull; [MIT License](https://gh.io/mit)

</footer>

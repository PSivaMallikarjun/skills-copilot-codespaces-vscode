import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BATCH1_SKILL_NAMES = (
    "dcf-valuation-modeler",
    "comps-peer-analyzer",
    "lbo-deal-structurer",
    "ma-accretion-dilution-engine",
    "startup-cap-table-and-esop-modeler",
    "three-statement-modeler",
)
BATCH2_SKILL_NAMES = (
    "capex-roi-evaluator",
    "variance-commentary-writer",
    "working-capital-and-dupont-analyzer",
    "treasury-fx-and-liquidity-hedger",
    "saas-and-unit-economics-profiler",
    "finops-and-ai-roi-business-case-builder",
)
ALL_SKILL_NAMES = BATCH1_SKILL_NAMES + BATCH2_SKILL_NAMES
BATCH3_SKILL_NAMES = (
    "options-derivatives-pricer",
    "portfolio-risk-optimizer",
    "monte-carlo-stochastic-simulator",
    "fixed-income-bond-analytics",
    "operations-research-capital-allocator",
    "macro-regime-and-rbi-policy-stress-tester",
)
ALL_SKILL_NAMES += BATCH3_SKILL_NAMES
BATCH4_SKILL_NAMES = (
    "credit-risk-and-covenant-scorer",
    "forensic-earnings-quality-detector",
    "financial-model-auditor-and-cleaner",
    "esg-and-green-finance-scorer",
    "indian-corporate-tax-and-gst-modeler",
    "sebi-lodr-and-disclosure-auditor",
)
ALL_SKILL_NAMES += BATCH4_SKILL_NAMES
PLANNED_SKILL_NAMES = ()


def sample_for(skill):
    path = ROOT / ".github" / "skills" / skill / "examples" / "sample_input.json"
    return json.loads(path.read_text(encoding="utf-8"))


def run_calculator(skill, payload=None):
    skill_dir = ROOT / ".github" / "skills" / skill
    script = skill_dir / "scripts" / "calculator.py"
    input_path = skill_dir / "examples" / "sample_input.json"
    if payload is None:
        command = [sys.executable, str(script), "--input", str(input_path)]
        return subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    with tempfile.TemporaryDirectory() as temp_dir:
        custom_input = Path(temp_dir) / "input.json"
        custom_input.write_text(json.dumps(payload), encoding="utf-8")
        command = [sys.executable, str(script), "--input", str(custom_input)]
        return subprocess.run(command, cwd=ROOT, capture_output=True, text=True)


def parse_result(process):
    if process.returncode != 0:
        raise AssertionError(f"Calculator failed:\n{process.stderr}")
    result, _ = json.JSONDecoder().raw_decode(process.stdout)
    if "\n|" not in process.stdout:
        raise AssertionError("Calculator output is missing its Markdown summary table.")
    return result


class BatchOneCalculatorTests(unittest.TestCase):
    def test_readme_catalogs_all_24_skills(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for skill in ALL_SKILL_NAMES + PLANNED_SKILL_NAMES:
            with self.subTest(skill=skill):
                self.assertIn(skill, readme)

    def test_skill_metadata_and_required_sections_match_folder_names(self):
        required_sections = (
            "## Objective & Business Value",
            "## Required Inputs",
            "## Financial Methodology & Formulas",
            "## Execution Workflow",
            "## Edge-Case Guardrails",
            "## Output Presentation Standard",
        )
        for skill in ALL_SKILL_NAMES:
            with self.subTest(skill=skill):
                folder = ROOT / ".github" / "skills" / skill
                document = (folder / "SKILL.md").read_text(encoding="utf-8")
                frontmatter = re.match(r"\A---\r?\n(.*?)\r?\n---\r?\n", document, re.S)
                self.assertIsNotNone(frontmatter)
                self.assertIn(f"name: {skill}", frontmatter.group(1))
                self.assertIn("description:", frontmatter.group(1))
                self.assertIn("license: MIT", frontmatter.group(1))
                self.assertTrue(all(section in document for section in required_sections))
                self.assertTrue((folder / "scripts" / "calculator.py").is_file())
                json.loads((folder / "examples" / "sample_input.json").read_text(encoding="utf-8"))

    def test_all_six_samples_emit_json_and_summary_tables(self):
        processes = {skill: run_calculator(skill)         for skill in BATCH1_SKILL_NAMES}
        outputs = {skill: parse_result(process) for skill, process in processes.items()}
        self.assertEqual(len(outputs["dcf-valuation-modeler"]["forecast"]), 5)
        self.assertAlmostEqual(outputs["dcf-valuation-modeler"]["assumptions"]["wacc"], 0.118875)
        self.assertEqual(outputs["comps-peer-analyzer"]["multiples"]["EV/EBITDA"]["peer_count"], 4)
        self.assertIn("Equity high", processes["comps-peer-analyzer"].stdout)
        self.assertEqual(len(outputs["lbo-deal-structurer"]["exit_returns"]), 5)
        self.assertAlmostEqual(outputs["lbo-deal-structurer"]["entry"]["sponsor_equity"], 430.0)
        self.assertIn("Mandatory due", processes["lbo-deal-structurer"].stdout)
        self.assertEqual(len(outputs["ma-accretion-dilution-engine"]["eps_analysis"]), 2)
        self.assertAlmostEqual(outputs["ma-accretion-dilution-engine"]["purchase"]["new_buyer_shares"], 7.2)
        self.assertIn("Purchase price allocation", processes["ma-accretion-dilution-engine"].stdout)
        self.assertEqual(len(outputs["startup-cap-table-and-esop-modeler"]["round_schedule"]), 4)
        self.assertIn("As-converted investor proceeds", processes["startup-cap-table-and-esop-modeler"].stdout)
        self.assertLess(outputs["three-statement-modeler"]["max_forecast_balance_check"], 1e-8)
        self.assertIn("Cash flow statement", processes["three-statement-modeler"].stdout)

    def test_batch_two_samples_and_required_outputs(self):
        processes = {skill: run_calculator(skill) for skill in BATCH2_SKILL_NAMES}
        outputs = {skill: parse_result(process) for skill, process in processes.items()}
        capex = outputs["capex-roi-evaluator"]
        self.assertIn(capex["irr_status"], {"unique", "multiple"})
        self.assertIn("Stress discount rate", processes["capex-roi-evaluator"].stdout)
        variance = outputs["variance-commentary-writer"]
        self.assertAlmostEqual(variance["components"]["reconciliation_difference"], 0, places=8)
        self.assertIn("Board commentary:", processes["variance-commentary-writer"].stdout)
        wc = outputs["working-capital-and-dupont-analyzer"]
        self.assertAlmostEqual(wc["periods"][0]["dupont"]["roe"], 0.20, places=10)
        self.assertIn("DuPont ROE", processes["working-capital-and-dupont-analyzer"].stdout)
        treasury = outputs["treasury-fx-and-liquidity-hedger"]
        self.assertEqual(len(treasury["base_case"]["weekly_forecast"]), 13)
        self.assertIn("FX-stress ending cash", processes["treasury-fx-and-liquidity-hedger"].stdout)
        saas = outputs["saas-and-unit-economics-profiler"]
        self.assertAlmostEqual(saas["metrics"]["gross_margin_adjusted_ltv"], 3744.0)
        self.assertAlmostEqual(saas["metrics"]["net_dollar_retention"], 1.14)
        finops = outputs["finops-and-ai-roi-business-case-builder"]
        self.assertAlmostEqual(finops["token_cost"]["monthly_inference_cost"], 2100.0)
        self.assertEqual(len(finops["business_case"]["adoption_sensitivity"]), 3)

    def test_batch_three_samples_and_required_outputs(self):
        processes = {skill: run_calculator(skill) for skill in BATCH3_SKILL_NAMES}
        outputs = {skill: parse_result(process) for skill, process in processes.items()}
        options = outputs["options-derivatives-pricer"]
        self.assertAlmostEqual(options["black_scholes_merton"]["price"], options["binomial"]["price"], places=2)
        self.assertEqual(len([key for key in options["black_scholes_merton"] if key != "price"]), 5)
        self.assertEqual(len(options["strategy_payoffs"]), 4)
        portfolio = outputs["portfolio-risk-optimizer"]
        weights = portfolio["minimum_variance_portfolio"]["weights"]
        self.assertAlmostEqual(sum(weights.values()), 1.0, places=8)
        self.assertTrue(all(weight >= 0 for weight in weights.values()))
        self.assertGreaterEqual(
            portfolio["risk"]["historical_cvar_per_period"],
            portfolio["risk"]["historical_var_per_period"],
        )
        monte_carlo = outputs["monte-carlo-stochastic-simulator"]
        self.assertEqual(monte_carlo["trials"], 10000)
        self.assertLess(monte_carlo["gbm_terminal_value"]["p10"], monte_carlo["gbm_terminal_value"]["p50"])
        self.assertLess(monte_carlo["gbm_terminal_value"]["p50"], monte_carlo["gbm_terminal_value"]["p90"])
        bond = outputs["fixed-income-bond-analytics"]
        self.assertAlmostEqual(bond["model_price_at_ytm"], bond["market_price"], places=6)
        self.assertGreater(bond["modified_duration_years"], 0)
        allocator = outputs["operations-research-capital-allocator"]
        self.assertLessEqual(allocator["binary_milp"]["total_capital_allocated"], allocator["budget"])
        self.assertGreaterEqual(allocator["continuous_lp"]["total_npv"], allocator["binary_milp"]["total_npv"])
        exclusive_selected = set(allocator["binary_milp"]["selected_projects"]) & {"PlantAutomation", "NewProductLine"}
        self.assertLessEqual(len(exclusive_selected), 1)
        self.assertAlmostEqual(
            sum(row["npv_contribution"] for row in allocator["binary_milp"]["project_allocations"]),
            allocator["binary_milp"]["total_npv"],
        )
        macro = outputs["macro-regime-and-rbi-policy-stress-tester"]
        self.assertEqual(len(macro["scenarios"]), 2)
        self.assertGreater(macro["scenarios"][0]["annual_interest_expense_change"], 0)

    def test_batch_three_seeded_simulation_is_reproducible(self):
        data = sample_for("monte-carlo-stochastic-simulator")
        first = parse_result(run_calculator("monte-carlo-stochastic-simulator", data))
        second = parse_result(run_calculator("monte-carlo-stochastic-simulator", data))
        self.assertEqual(first, second)

    def test_batch_four_samples_and_required_outputs(self):
        processes = {skill: run_calculator(skill) for skill in BATCH4_SKILL_NAMES}
        outputs = {skill: parse_result(process) for skill, process in processes.items()}
        credit = outputs["credit-risk-and-covenant-scorer"]
        self.assertEqual(len(credit["quarters"]), 2)
        self.assertAlmostEqual(credit["quarters"][0]["dscr"], 95.0 / 65.0)
        self.assertLess(credit["quarters"][0]["covenant_headroom"]["net_debt_to_ebitda"], 0)
        forensic = outputs["forensic-earnings-quality-detector"]
        self.assertGreaterEqual(forensic["piotroski_f_score"], 0)
        self.assertLessEqual(forensic["piotroski_f_score"], 9)
        self.assertEqual(len(forensic["piotroski_criteria"]), 9)
        audit = outputs["financial-model-auditor-and-cleaner"]
        self.assertEqual(audit["summary"]["subtotal_mismatches"], 1)
        self.assertEqual(audit["summary"]["balance_mismatches"], 1)
        esg = outputs["esg-and-green-finance-scorer"]
        self.assertAlmostEqual(esg["weighted_esg_score"], 80.0)
        self.assertAlmostEqual(esg["carbon_adjusted_ebitda"], 79.15)
        self.assertEqual(esg["sustainability_linked_loan"]["margin_adjustment_bps"], 25)
        tax = outputs["indian-corporate-tax-and-gst-modeler"]
        self.assertAlmostEqual(tax["current_tax_comparison"]["section_115baa_tax"], 251.68)
        self.assertAlmostEqual(tax["gst"]["annual_working_capital_finance_cost"], 2.55649315068)
        self.assertAlmostEqual(tax["deferred_tax"]["gross_deferred_tax_liability"], 5.0336)
        self.assertAlmostEqual(tax["deferred_tax"]["gross_deferred_tax_asset"], 5.0336)
        sebi = outputs["sebi-lodr-and-disclosure-auditor"]
        self.assertAlmostEqual(sebi["configured_material_rpt_threshold_inr_crore"], 200.0)
        self.assertTrue(sebi["related_party_transactions"][0]["material"])
        self.assertEqual(sebi["overall_status"], "gap")
        aggregation_case = sample_for("sebi-lodr-and-disclosure-auditor")
        aggregation_case["transactions"] = [
            {
                "name": f"Service tranche {index}",
                "amount_inr_crore": 120.0,
                "related_party": True,
                "related_party_name": "Same Counterparty",
                "audit_committee_prior_approval": True,
                "shareholder_prior_approval": False,
                "included_in_half_yearly_disclosure": True,
            }
            for index in range(2)
        ]
        aggregated = parse_result(run_calculator("sebi-lodr-and-disclosure-auditor", aggregation_case))
        self.assertTrue(all(row["material"] for row in aggregated["related_party_transactions"]))
        self.assertEqual(aggregated["related_party_transactions"][0]["aggregate_related_party_amount_inr_crore"], 240.0)

    def test_spreadsheet_auditor_checks_csv_and_excel_hygiene(self):
        skill = "financial-model-auditor-and-cleaner"
        script = ROOT / ".github" / "skills" / skill / "scripts" / "calculator.py"
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            csv_path = temp_path / "input.csv"
            csv_path.write_text("amount,amount\n10,bad\n,12\n", encoding="utf-8")
            payload = {
                "currency": "USD",
                "data_file": "input.csv",
                "numeric_columns": {"CSV": ["amount.1"]},
                "model_checks": {},
            }
            input_path = temp_path / "input.json"
            input_path.write_text(json.dumps(payload), encoding="utf-8")
            process = subprocess.run(
                [sys.executable, str(script), "--input", str(input_path)],
                cwd=ROOT, capture_output=True, text=True,
            )
            csv_result = parse_result(process)["spreadsheet_audit"][0]
            self.assertEqual(csv_result["duplicate_headers"], ["amount"])
            self.assertEqual(csv_result["blank_cells"], 1)
            self.assertEqual(csv_result["numeric_column_issues"][0]["rows"], [2])

            from openpyxl import Workbook
            workbook = Workbook()
            sheet = workbook.active
            sheet.title = "Inputs"
            sheet.append(["metric", "metric", "amount"])
            sheet.append([1, "bad", "#REF!"])
            sheet["D2"] = "=1/0"
            workbook_path = temp_path / "input.xlsx"
            workbook.save(workbook_path)
            payload["data_file"] = "input.xlsx"
            payload["numeric_columns"] = {"Inputs": ["metric.1"]}
            input_path.write_text(json.dumps(payload), encoding="utf-8")
            process = subprocess.run(
                [sys.executable, str(script), "--input", str(input_path)],
                cwd=ROOT, capture_output=True, text=True,
            )
            excel_result = parse_result(process)["spreadsheet_audit"][0]
            self.assertEqual(excel_result["duplicate_headers"], ["metric"])
            self.assertTrue(excel_result["formula_error_cells"])
            self.assertTrue(excel_result["numeric_column_issues"])

    def test_capex_reports_all_real_irr_roots(self):
        data = {
            "currency": "USD",
            "initial_investment": 100.0,
            "forecast_cash_flows": [230.0, -132.0],
            "discount_rate": 0.10,
            "reinvestment_rate": 0.08,
            "hurdle_rate": 0.12,
            "stress_discount_rates": [0.10, 0.12],
        }
        result = parse_result(run_calculator("capex-roi-evaluator", data))
        self.assertEqual(result["irr_status"], "multiple")
        self.assertEqual(len(result["irr_values"]), 2)
        self.assertAlmostEqual(result["irr_values"][0], 0.10, places=6)
        self.assertAlmostEqual(result["irr_values"][1], 0.20, places=6)

    def test_finops_zero_cash_realization_does_not_claim_payback(self):
        data = sample_for("finops-and-ai-roi-business-case-builder")
        data["cash_realization_pct"] = 0.0
        result = parse_result(run_calculator("finops-and-ai-roi-business-case-builder", data))
        self.assertIsNone(result["business_case"]["payback_months"])

    def test_dcf_rejects_terminal_growth_at_or_above_wacc(self):
        data = sample_for("dcf-valuation-modeler")
        data["terminal_growth_rate"] = 0.20
        process = run_calculator("dcf-valuation-modeler", data)
        self.assertEqual(process.returncode, 2)
        self.assertIn("terminal growth", process.stderr.lower())

    def test_lbo_surfaces_cash_shortfall_instead_of_sweeping_negative_cash(self):
        data = sample_for("lbo-deal-structurer")
        data["capex"] = [1000.0] * len(data["capex"])
        result = parse_result(run_calculator("lbo-deal-structurer", data))
        self.assertTrue(any(row["liquidity_shortfall_below_minimum"] > 0 for row in result["annual_schedule"]))

    def test_merger_rejects_consideration_mix_that_does_not_sum_to_one(self):
        data = sample_for("ma-accretion-dilution-engine")
        data["stock_pct"] = 0.25
        process = run_calculator("ma-accretion-dilution-engine", data)
        self.assertEqual(process.returncode, 2)
        self.assertIn("sum to 1", process.stderr)

    def test_cap_table_ownership_and_exit_proceeds_reconcile(self):
        result = parse_result(run_calculator("startup-cap-table-and-esop-modeler"))
        ownership = sum(row["ownership_pct"] for row in result["cap_table"])
        self.assertAlmostEqual(ownership, 1.0, places=10)
        for scenario in result["liquidation_scenarios"]:
            pref = scenario["preference_only"]
            self.assertAlmostEqual(
                sum(pref["round_payouts"].values()) + pref["common_pool_payout"],
                scenario["exit_value"],
                places=8,
            )

    def test_three_statement_model_balances_and_rejects_unbalanced_opening(self):
        result = parse_result(run_calculator("three-statement-modeler"))
        self.assertTrue(all(abs(row["balance_check"]) < 1e-8 for row in result["balance_sheet"]))
        data = sample_for("three-statement-modeler")
        data["opening_balance_sheet"]["cash"] += 1
        process = run_calculator("three-statement-modeler", data)
        self.assertEqual(process.returncode, 2)
        self.assertIn("does not balance", process.stderr)


if __name__ == "__main__":
    unittest.main()

"""Test senza collegamento a Supabase: verifica funzioni pure e write mirate."""
import ast
import pathlib
import re
import unittest
from types import SimpleNamespace
from unittest import mock

import pandas as pd

SOURCE = pathlib.Path(__file__).resolve().parents[1] / "Betting_Manager_v2_preview.py"
source_text = SOURCE.read_text(encoding="utf-8")
tree = ast.parse(source_text, filename=str(SOURCE))

functions = {
    "split_bet_note", "pack_bet_note", "enrich_bets", "metrics_for",
    "normalize_bets", "normalize_costs",
    "bankroll_snapshot", "max_drawdown", "strategy_performance",
    "selections_performance", "_sb_insert", "_sb_update", "_sb_delete",
    "_test_writes_active", "_require_test_writes",
    "_bet_payload", "_cost_payload",
}
constants = {"BET_COLUMNS", "COST_COLUMNS", "STRATEGIES", "LEG_RESULTS", "BET_META_PATTERN"}
nodes = []
for node in tree.body:
    if isinstance(node, ast.FunctionDef) and node.name in functions:
        nodes.append(node)
    if isinstance(node, ast.Assign) and any(
        isinstance(target, ast.Name) and target.id in constants for target in node.targets
    ):
        nodes.append(node)

env = {"pd": pd, "re": re, "st": SimpleNamespace(secrets={})}
exec(compile(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])), str(SOURCE), "exec"), env)


def bets_fixture():
    return pd.DataFrame([
        {"id": 1, "data": pd.Timestamp("2025-03-01"), "esito": "Vinta", "stake": 10.0,
         "ritorno": 18.0, "profitto": 8.0, "quota": 1.8, "tipo": "Singola",
         "note": "[BM2|PRE-MATCH|Vinta|Non registrato] prova", "evento_1": "A", "evento_2": ""},
        {"id": 2, "data": pd.Timestamp("2026-03-01"), "esito": "Cashout", "stake": 10.0,
         "ritorno": 7.0, "profitto": -3.0, "quota": 1.9, "tipo": "Multipla",
         "note": "[BM2|LIVE|Vinta|Persa] altra", "evento_1": "A", "evento_2": "B"},
        {"id": 3, "data": pd.Timestamp("2026-03-02"), "esito": "Persa", "stake": 5.0,
         "ritorno": 0.0, "profitto": -5.0, "quota": 2.0, "tipo": "Singola",
         "note": "storica senza etichetta", "evento_1": "B", "evento_2": ""},
        {"id": 4, "data": pd.Timestamp("2026-03-03"), "esito": "Void", "stake": 4.0,
         "ritorno": 4.0, "profitto": 0.0, "quota": 2.0, "tipo": "Singola",
         "note": "", "evento_1": "C", "evento_2": ""},
        {"id": 5, "data": pd.Timestamp("2026-03-04"), "esito": "Aperta", "stake": 8.0,
         "ritorno": 0.0, "profitto": 0.0, "quota": 1.7, "tipo": "Multipla",
         "note": "[BM2|PRE-MATCH|Non registrato|Non registrato]", "evento_1": "D", "evento_2": "E"},
    ])


class FinancialsTests(unittest.TestCase):
    def setUp(self):
        self.bets = bets_fixture()
        self.costs = pd.DataFrame([{"importo": 15.0}])

    def test_cashout_is_counted_as_settled(self):
        result = env["metrics_for"](self.bets, self.costs, 1000)
        self.assertEqual(result["n_bets"], 4)
        self.assertEqual(result["cashouts"], 1)
        self.assertAlmostEqual(result["total_staked"], 29)
        self.assertAlmostEqual(result["total_return"], 29)
        self.assertAlmostEqual(result["betting_profit"], 0)
        self.assertAlmostEqual(result["net_profit"], -15)

    def test_software_cost_does_not_reduce_bankroll(self):
        result = env["metrics_for"](self.bets, self.costs, 1000)
        self.assertAlmostEqual(result["bankroll"], 1000.0)
        self.assertAlmostEqual(result["bankroll_available"], 992.0)
        self.assertAlmostEqual(result["open_stake"], 8.0)
        more_costs = pd.DataFrame([{"importo": 1000.0}])
        other = env["metrics_for"](self.bets, more_costs, 1000)
        self.assertEqual(result["bankroll"], other["bankroll"])
        self.assertNotEqual(result["net_profit"], other["net_profit"])

    def test_yearly_balance_includes_prior_year_profit(self):
        snapshot = env["bankroll_snapshot"](self.bets, 1000, pd.Timestamp("2026-12-31"))
        self.assertAlmostEqual(snapshot["total"], 1000)
        self.assertAlmostEqual(snapshot["available"], 992)
        older = env["bankroll_snapshot"](self.bets, 1000, pd.Timestamp("2025-12-31"))
        self.assertAlmostEqual(older["total"], 1008)
        self.assertAlmostEqual(older["available"], 1008)

    def test_drawdown_includes_cashout_but_not_costs(self):
        self.assertAlmostEqual(env["max_drawdown"](self.bets, 1000), 8.0)
        # 1008 (peak) -> 1005 (cashout) -> 1000 (persa), void 0.

    def test_hit_rate_excludes_cashout_and_void(self):
        result = env["metrics_for"](self.bets, self.costs, 1000)
        self.assertEqual(result["won"], 1)
        self.assertEqual(result["lost"], 1)
        self.assertAlmostEqual(result["hit"], 0.5)

    def test_empty_no_bets(self):
        result = env["metrics_for"](self.bets.iloc[:0], self.costs, 1000)
        self.assertEqual(result["bankroll"], 1000)
        self.assertEqual(result["net_profit"], -15)
        self.assertEqual(result["roi_bet"], 0)


class StrategyTests(unittest.TestCase):
    def test_note_roundtrip_and_legacy_note(self):
        val = env["pack_bet_note"]("prova", "LIVE", "Vinta", "Persa")
        self.assertEqual(env["split_bet_note"](val), ("LIVE", "Vinta", "Persa", "prova"))
        self.assertEqual(env["split_bet_note"]("mia nota"),
                         ("Non classificata", "Non registrato", "Non registrato", "mia nota"))

    def test_legacy_null_text_fields_are_blank_not_nan(self):
        bets = env["normalize_bets"](pd.DataFrame([{
            "id": 3, "data": "2026-02-01", "note": None,
            "evento_1": float("nan"), "evento_2": None,
        }]))
        self.assertEqual(bets.iloc[0]["note"], "")
        self.assertEqual(bets.iloc[0]["evento_1"], "")
        self.assertEqual(bets.iloc[0]["evento_2"], "")
        costs = env["normalize_costs"](pd.DataFrame([{
            "id": 1, "data": "2026-02-01", "note": None,
        }]))
        self.assertEqual(costs.iloc[0]["note"], "")

    def test_invalid_markup_does_not_erase_notes(self):
        raw = "[BM2|Sconosciuta|Vinta|Persa] un dato"
        self.assertEqual(env["split_bet_note"](raw)[3], raw)

    def test_strategy_grouping_separates_old_bets(self):
        out = env["strategy_performance"](bets_fixture()).set_index("Strategia")
        self.assertEqual(int(out.loc["PRE-MATCH", "Giocate aperte"]), 1)
        self.assertEqual(int(out.loc["LIVE", "Cashout"]), 1)
        self.assertEqual(int(out.loc["Non classificata", "Giocate chiuse"]), 2)

    def test_multiple_legs_do_not_double_ticket_count(self):
        bets = bets_fixture()
        legs = env["selections_performance"](bets)
        self.assertEqual((legs["total"], legs["won"], legs["lost"]), (2, 1, 1))
        self.assertEqual(env["metrics_for"](bets, pd.DataFrame(columns=["importo"]), 0)["n_bets"], 4)


class ReadOnlyTests(unittest.TestCase):
    def test_test_branch_is_read_only_without_opt_in(self):
        old = env["st"]
        env["st"] = SimpleNamespace(secrets={})
        try:
            self.assertFalse(env["_test_writes_active"]())
            with self.assertRaises(RuntimeError):
                env["_require_test_writes"]()
            env["st"] = SimpleNamespace(secrets={"bm_v2_enable_writes": True})
            self.assertFalse(env["_test_writes_active"]())
            with self.assertRaises(RuntimeError):
                env["_require_test_writes"]()
        finally:
            env["st"] = old


class WriteSafetyTests(unittest.TestCase):
    def setUp(self):
        self.requests = mock.Mock()
        self.old = {}
        for name, value in {
            "requests": self.requests,
            "_supabase_cfg": lambda: ("https://test.invalid", "not-a-real-key"),
            "_resolve_table": lambda logical: logical,
            "_sb_headers": lambda prefer=None: {"Prefer": prefer},
            "_require_test_writes": lambda: None,
        }.items():
            self.old[name] = env.get(name)
            env[name] = value

    def tearDown(self):
        for name, value in self.old.items():
            if value is None:
                env.pop(name, None)
            else:
                env[name] = value

    def test_only_one_id_is_updated(self):
        response = self.requests.patch.return_value
        response.status_code = 200
        response.text = '[{"id":42}]'
        response.json.return_value = [{"id": 42}]
        env["_sb_update"]("giocate", 42, {"stake": 11.0})
        self.assertEqual(self.requests.patch.call_args.kwargs["params"], {"id": "eq.42"})
        response.json.return_value = []
        with self.assertRaises(RuntimeError):
            env["_sb_update"]("giocate", 42, {"stake": 11.0})

    def test_only_one_id_is_deleted(self):
        response = self.requests.delete.return_value
        response.status_code = 200
        response.text = '[{"id":7}]'
        response.json.return_value = [{"id": 7}]
        env["_sb_delete"]("spese", 7)
        self.assertEqual(self.requests.delete.call_args.kwargs["params"], {"id": "eq.7"})
        response.json.return_value = []
        with self.assertRaises(RuntimeError):
            env["_sb_delete"]("spese", 7)

    def test_old_mass_sync_functions_removed(self):
        self.assertNotIn("def save_bets", source_text)
        self.assertNotIn("def save_costs", source_text)
        self.assertIn("_sb_update('giocate', sid, _bet_payload(updated))", source_text)
        self.assertIn("_sb_delete('spese', cost_sid)", source_text)



class RouterPreviewTests(unittest.TestCase):
    def test_existing_app_keeps_original_as_default(self):
        router = SOURCE.with_name("Betting_Manager_v1_9_1_supabase_fix.py").read_text(encoding="utf-8")
        self.assertIn("['Versione attuale', 'V2 anteprima (sola lettura)']", router)
        self.assertIn("runpy.run_path", router)
        self.assertIn("Betting_Manager_v2_preview.py", router)

    def test_preview_has_no_page_config_or_enabled_write_buttons(self):
        self.assertNotIn("st.set_page_config(", source_text)
        self.assertIn("def _test_writes_active():", source_text)
        self.assertIn("return False", source_text)
        self.assertIn("disabled=True", source_text)

if __name__ == "__main__":
    unittest.main()

"""Test senza collegamento a Supabase: verifica funzioni pure e write mirate."""
import ast
import pathlib
import re
import json
import zipfile
import unittest
from types import SimpleNamespace
from unittest import mock
from io import BytesIO

import pandas as pd

SOURCE = pathlib.Path(__file__).resolve().parents[1] / "Betting_Manager_v1_9_1_supabase_fix.py"
source_text = SOURCE.read_text(encoding="utf-8")
tree = ast.parse(source_text, filename=str(SOURCE))

functions = {
    "split_bet_note", "pack_bet_note", "enrich_bets", "metrics_for",
    "normalize_bets", "normalize_costs",
    "bankroll_snapshot", "max_drawdown", "strategy_performance",
    "selections_performance", "_sb_insert", "_sb_update", "_sb_delete",
    "_bet_payload", "_cost_payload", "export_csv_backup", "export_excel",
    "load_config", "save_config",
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

env = {"pd": pd, "re": re, "json": json, "zipfile": zipfile, "BytesIO": BytesIO,
       "st": SimpleNamespace(secrets={}, session_state={})}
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


class SettingsTests(unittest.TestCase):
    def test_requirements_have_real_newlines_and_openpyxl(self):
        path = SOURCE.with_name("requirements.txt")
        lines = path.read_text(encoding="utf-8").splitlines()
        self.assertIn("openpyxl>=3.1", lines)
        self.assertIn("streamlit>=1.40", lines)

    def test_excel_backup_contains_data(self):
        raw = env["export_excel"](bets_fixture(), pd.DataFrame([{
            "id": 1, "data": pd.Timestamp("2026-03-01"), "servizio": "FootyStats",
            "categoria": "Software / Stats", "importo": 24.0,
            "periodicita": "Mensile", "note": "",
        }]), {"capitale_iniziale": 1000.0})
        content = pd.read_excel(BytesIO(raw), sheet_name=None)
        self.assertEqual(set(content), {"GIOCATE", "SPESE", "CONFIG"})
        self.assertEqual(len(content["GIOCATE"]), 5)
        self.assertEqual(content["CONFIG"]["capitale_iniziale"].iloc[0], 1000.0)

    def test_zip_fallback_backup_is_valid(self):
        b = bets_fixture()
        c = pd.DataFrame([{"importo": 24.0}])
        raw = env["export_csv_backup"](b, c, {"capitale_iniziale": 1000.0})
        with zipfile.ZipFile(BytesIO(raw)) as archive:
            self.assertEqual(set(archive.namelist()),
                             {"giocate.csv", "spese.csv", "config.json"})
            saved = pd.read_csv(archive.open("giocate.csv"))
            self.assertEqual(len(saved), 5)
            self.assertEqual(json.loads(archive.read("config.json"))
                             ["capitale_iniziale"], 1000.0)

    def test_load_config_tells_user_if_missing_or_unreadable(self):
        old = env.get("_sb_select")
        orig = env["st"]
        env["st"] = SimpleNamespace(secrets={}, session_state={})
        try:
            env["_sb_select"] = lambda logical: [{"id": 1, "chiave": "capitale_iniziale", "valore": "750"}]
            self.assertEqual(env["load_config"]()["capitale_iniziale"], 750)
            env["_sb_select"] = lambda logical: []
            self.assertEqual(env["load_config"]()["capitale_iniziale"], 1000)
            self.assertIn("bm_config_warning", env["st"].session_state)
            def broken(_):
                raise RuntimeError("config not readable")
            env["_sb_select"] = broken
            self.assertIn("capitale_iniziale", env["load_config"]())
            self.assertIn("config not readable", env["st"].session_state["bm_config_warning"])
        finally:
            env["st"] = orig
            if old is None:
                env.pop("_sb_select", None)
            else:
                env["_sb_select"] = old

    def test_save_config_only_targets_config_table(self):
        old = {n: env.get(n) for n in ("_sb_select", "_sb_update", "_sb_insert")}
        seen = []
        env["_sb_select"] = lambda logical: [{"id": 8, "chiave": "capitale_iniziale", "valore": "1000"}]
        env["_sb_update"] = lambda logical, record_id, data: seen.append((logical,record_id,data))
        env["_sb_insert"] = lambda logical, data: seen.append(("insert",logical,data))
        try:
            env["save_config"]({"capitale_iniziale": 1200.0})
            self.assertEqual(seen, [("config",8,{"chiave":"capitale_iniziale","valore":"1200.0"})])
        finally:
            for n, x in old.items():
                if x is None:
                    env.pop(n, None)
                else:
                    env[n] = x


class WriteSafetyTests(unittest.TestCase):
    def setUp(self):
        self.requests = mock.Mock()
        self.old = {}
        for name, value in {
            "requests": self.requests,
            "_supabase_cfg": lambda: ("https://test.invalid", "not-a-real-key"),
            "_resolve_table": lambda logical: logical,
            "_sb_headers": lambda prefer=None: {"Prefer": prefer},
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


if __name__ == "__main__":
    unittest.main()

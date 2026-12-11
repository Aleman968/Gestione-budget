"""Test senza Supabase per i rinnovi automatici."""
import copy
import json
import unittest
from datetime import date

import pandas as pd

from betting_recurring import add_anchor_months, sync_recurring_costs, save_subscription, CONFIG_PREFIX


class FakeDB:
    def __init__(self, costs):
        self.rows = {
            "config": [{"id": 1, "chiave": "capitale_iniziale", "valore": "1000"}],
            "spese": copy.deepcopy(costs),
        }
        self.calls = []
    def select(self, table):
        return copy.deepcopy(self.rows[table])
    def insert(self, table, row):
        new = dict(row)
        new["id"] = max((x["id"] for x in self.rows[table]), default=0) + 1
        self.rows[table].append(new)
        self.calls.append(("insert", table, new))
        return [copy.deepcopy(new)]
    def update(self, table, row_id, payload):
        for row in self.rows[table]:
            if row["id"] == row_id:
                row.update(payload)
                return
        raise KeyError(row_id)
    def costs_df(self):
        return pd.DataFrame(self.rows["spese"])


def original_cost(at="2026-12-10", amount=30, periodicity="Mensile", service="FootyStats"):
    return [{
        "id": 12, "data": at, "servizio": service,
        "categoria": "Software / Stats", "importo": amount,
        "periodicita": periodicity, "note": "",
    }]


def sync(db, day):
    return sync_recurring_costs(db.costs_df(), db.select, db.insert, db.update, lambda x:x, today=day)


class RecurringTests(unittest.TestCase):
    def test_calendar_anchor_no_drift(self):
        anchor = date(2027, 1, 31)
        self.assertEqual(add_anchor_months(anchor, 1), date(2027, 2, 28))
        self.assertEqual(add_anchor_months(anchor, 2), date(2027, 3, 31))
        self.assertEqual(add_anchor_months(date(2028, 1, 31), 1), date(2028, 2, 29))

    def test_future_not_charged_and_same_day_repeated_safe(self):
        db = FakeDB(original_cost())
        subs, added = sync(db, date(2026, 12, 12))
        self.assertEqual(added, 0)
        self.assertEqual(len(subs), 1)
        self.assertEqual(sync(db, date(2026, 12, 12))[1], 0)
        self.assertEqual(len(db.rows["spese"]), 1)

    def test_cross_year_and_missed_months(self):
        db = FakeDB(original_cost())
        sync(db, date(2026, 12, 12))  # attivazione
        subs, added = sync(db, date(2027, 3, 15))
        self.assertEqual(added, 3)
        self.assertEqual([x["data"] for x in db.rows["spese"]], [
            "2026-12-10", "2027-01-10", "2027-02-10", "2027-03-10"])
        self.assertEqual(sum(r["importo"] for r in db.rows["spese"]), 120)
        self.assertEqual(sync(db, date(2027, 3, 20))[1], 0)

    def test_historical_manual_rows_not_duplicated(self):
        older = original_cost("2026-10-10")[0]
        older["id"] = 10
        middle = original_cost("2026-11-10")[0]
        middle["id"] = 11
        db = FakeDB([older, middle] + original_cost())
        self.assertEqual(sync(db, date(2027, 1, 10))[1], 1)
        self.assertEqual(len(db.rows["spese"]), 4)

    def test_manual_current_month_prevents_duplicate(self):
        db = FakeDB(original_cost())
        sync(db, date(2026, 12, 15))
        manual = original_cost("2027-01-12")[0]
        manual["id"] = 13
        db.rows["spese"].append(manual)
        self.assertEqual(sync(db, date(2027, 1, 31))[1], 0)

    def test_suspend_resume_future_price(self):
        db = FakeDB(original_cost())
        sub = sync(db, date(2026, 12, 15))[0][0]
        save_subscription(sub, 42, False, db.select, db.update)
        self.assertEqual(sync(db, date(2027, 3, 20))[1], 0)
        sub = sync(db, date(2027, 3, 20))[0][0]
        save_subscription(sub, 42, True, db.select, db.update, today=date(2027, 3, 20))
        self.assertEqual(sync(db, date(2027, 3, 21))[1], 0)
        self.assertEqual(sync(db, date(2027, 4, 10))[1], 1)
        self.assertEqual(db.rows["spese"][-1]["importo"], 42.0)
        self.assertEqual(db.rows["spese"][-1]["data"], "2027-04-10")

    def test_quarterly_schedule(self):
        db = FakeDB(original_cost(periodicity="Trimestrale"))
        sync(db, date(2026, 12, 11))  # attivazione
        self.assertEqual(sync(db, date(2027, 3, 15))[1], 1)
        self.assertEqual(db.rows["spese"][-1]["data"], "2027-03-10")

    def test_legacy_record_does_not_create_past_costs_on_activation(self):
        db = FakeDB(original_cost("2025-01-10"))
        self.assertEqual(sync(db, date(2026, 12, 11))[1], 0)
        self.assertEqual(len(db.rows["spese"]), 1)
        self.assertEqual(sync(db, date(2027, 1, 10))[1], 1)

    def test_one_off_no_subscription(self):
        db = FakeDB(original_cost(periodicity="Una tantum"))
        self.assertEqual(sync(db, date(2028, 2, 1)), ([], 0))
        self.assertEqual(len(db.rows["spese"]), 1)

    def test_corrupted_config_does_not_make_charges(self):
        db = FakeDB(original_cost())
        db.rows["config"].append({"id": 2, "chiave": CONFIG_PREFIX + "12", "valore": "garbage"})
        with self.assertRaises(ValueError):
            sync(db, date(2027, 2, 1))
        self.assertEqual(len(db.rows["spese"]), 1)


if __name__ == "__main__":
    unittest.main()

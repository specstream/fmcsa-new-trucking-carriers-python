import csv
import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent / "recipes")]

from mock_carriers import CarriersMock  # noqa: E402

import new_carriers as nc  # noqa: E402


class NewCarriersTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mock = CarriersMock()
        nc.API = cls.mock.base

    @classmethod
    def tearDownClass(cls):
        cls.mock.close()

    def setUp(self):
        self.mock.calls.clear()
        os.environ.pop("SPECSTREAM_API_KEY", None)

    def test_page_for(self):
        self.assertEqual(nc.page_for(None), "/data/carriers/new")
        self.assertEqual(nc.page_for("New York"), "/data/carriers/new/new-york")
        with self.assertRaises(ValueError):
            nc.page_for("../etc")

    def test_monitor_and_states_need_no_key(self):
        self.assertEqual([t["monthly_cents"] for t in nc.monitor()["tiers"]], [19900, 49900])
        self.assertEqual([s["code"] for s in nc.states()], ["TX", "AK", "GU"], "most first, a null count last")
        self.assertTrue(all(c["auth"] is None for c in self.mock.calls))

    def test_sample_is_free_with_blank_contacts(self):
        found = nc.sample("texas")
        self.assertEqual(self.mock.calls[0]["params"], {"page": "/data/carriers/new/texas", "format": "json"})
        self.assertIsNone(self.mock.calls[0]["auth"])
        self.assertEqual([r["Phone"] for r in found["rows"]], ["", ""])
        with self.assertRaises(nc.SpecStreamError) as caught:
            nc.sample("atlantis")
        self.assertEqual(caught.exception.status, 404)

    def test_rows_price_only_by_default(self):
        found = nc.rows("texas", key="test-key")
        self.assertEqual((found["rows"], found["new_rows_waiting"], found["price_cents_all"]), ([], 4, 20))
        self.assertEqual(self.mock.calls[0]["params"]["max_cents"], "0")

    def test_rows_follow_the_cursor_within_budget(self):
        found = nc.rows(None, max_cents=15, key="test-key")
        self.assertEqual([r["_id"] for r in found["rows"]], ["r1", "r2", "r3"])
        self.assertEqual(found["spent_cents"], 15)
        self.assertEqual([c["params"]["max_cents"] for c in self.mock.calls], ["15", "5"])

    def test_rows_need_a_valid_key(self):
        with self.assertRaises(nc.SpecStreamError) as caught:
            nc.rows("texas", max_cents=100)
        self.assertEqual(caught.exception.code, "missing_api_key")
        self.assertEqual(self.mock.calls, [])
        with self.assertRaises(nc.SpecStreamError) as caught:
            nc.rows("texas", key="bad-key")
        self.assertEqual(caught.exception.status, 401)

    def test_cli(self):
        out = io.StringIO()
        with redirect_stdout(out):
            nc.main(["states"])
            nc.main(["sample", "--state", "texas"])
        text = out.getvalue()
        self.assertIn("TX  Texas", text)
        self.assertIn("1,323 new carriers in the list", text)

    def test_weekly_recipe_appends_and_remembers(self):
        import weekly_new_carriers as weekly

        os.environ["SPECSTREAM_API_KEY"] = "test-key"
        with tempfile.TemporaryDirectory() as tmp:
            target = os.path.join(tmp, "new.csv")
            with open(target + ".since", "w") as f:
                f.write("2026-11-10")
            with redirect_stdout(io.StringIO()):
                weekly.main(["--states", "texas", "--max-cents", "100", "--csv", target, "--min-units", "1"])
            with open(target) as f:
                kept = list(csv.DictReader(f))
            self.assertEqual([r["_id"] for r in kept], ["r2", "r3"], "r1 has 0 units, r4 has none")
            self.assertEqual(Path(target + ".since").read_text(), "2026-11-14")
            self.assertEqual(self.mock.calls[0]["params"]["since"], "2026-11-10")


if __name__ == "__main__":
    unittest.main()

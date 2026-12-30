import tempfile
import unittest
from pathlib import Path
from datetime import date
from contextlib import closing
from salesintel.db import initialize, connect
from salesintel.analytics import Filters, dashboard, detail_rows

class AnalyticsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.path = Path(cls.temp.name) / "test.db"
        initialize(cls.path)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def query(self, **kwargs):
        filters = Filters(date(2025,1,1), date(2025,12,31), **kwargs)
        with closing(connect(self.path)) as conn:
            return dashboard(conn, filters)

    def test_revenue_matches_groups(self):
        d=self.query()
        for key in ("regions","categories","channels","products","monthly"):
            self.assertAlmostEqual(sum(x["revenue"] for x in d[key]),d["totals"]["revenue"],places=2)
        self.assertEqual(sum(x["orders"] for x in d["products"]),d["totals"]["orders"])

    def test_margin_and_ticket(self):
        t=self.query()["totals"]
        self.assertAlmostEqual(t["margin"],100*t["profit"]/t["revenue"],places=1)
        self.assertAlmostEqual(t["ticket"],t["revenue"]/t["orders"],places=1)

    def test_filter_region(self):
        d=self.query(region="Nordeste")
        self.assertEqual([r["label"] for r in d["regions"]],["Nordeste"])
        self.assertLess(d["totals"]["revenue"],self.query()["totals"]["revenue"])

    def test_combined_filters(self):
        d=self.query(region="Nordeste",category="Tecnologia",channel="E-commerce")
        self.assertEqual([r["label"] for r in d["categories"]],["Tecnologia"])
        self.assertEqual([r["label"] for r in d["channels"]],["E-commerce"])

    def test_empty_and_injection_as_literal(self):
        d=self.query(region="' OR 1=1 --")
        self.assertEqual(d["totals"]["orders"],0)
        self.assertEqual(d["totals"]["margin"],0)

    def test_invalid_date(self):
        with self.assertRaises(ValueError):
            Filters(date(2025,2,1),date(2025,1,1))

    def test_forecast(self):
        d=self.query()
        self.assertEqual([r["label"] for r in d["forecast"]["points"]],["2026-01","2026-02","2026-03"])
        expected=round(sum(r["revenue"] for r in d["monthly"][-3:])/3,2)
        self.assertEqual(d["forecast"]["points"][0]["revenue"],expected)

    def test_partial_month_forecast(self):
        with closing(connect(self.path)) as conn:
            d=dashboard(conn,Filters(date(2025,1,15),date(2025,3,15)))
        self.assertEqual(d["forecast"]["points"],[])

    def test_export_matches_summary(self):
        f=Filters(date(2025,1,1),date(2025,12,31),category="Acessórios")
        with closing(connect(self.path)) as conn:
            rows=detail_rows(conn,f).fetchall(); d=dashboard(conn,f)
        self.assertEqual(len(rows),d["totals"]["orders"])
        self.assertAlmostEqual(sum(r["revenue_brl"] for r in rows),d["totals"]["revenue"],places=2)

    def test_seed_idempotent(self):
        before=self.query()["totals"]["orders"]
        initialize(self.path)
        self.assertEqual(before,self.query()["totals"]["orders"])

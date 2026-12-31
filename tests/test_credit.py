import tempfile
import unittest
from pathlib import Path

from examples.credit import HERE, load, stress


class Credit(unittest.TestCase):
    def setUp(self):
        self.book = load(HERE / "credit.csv")

    def test_single_year(self):
        case = dict(
            self.book[0], years=1, yield_bp=0, portfolio_pct=100, benchmark_pct=100
        )
        result = stress([case], 100)
        self.assertAlmostEqual(result["portfolio"], -10000 / 101)
        self.assertEqual(result["active"], 0)
        self.assertEqual(result["linear"], -100)

    def test_zero_and_convexity(self):
        self.assertEqual(stress(self.book, 0)["portfolio"], 0)
        up, down = (stress(self.book, s) for s in (100, -100))
        self.assertGreater(down["portfolio"], -up["portfolio"])
        self.assertLess(up["linear"], up["portfolio"])

    def test_decomposition(self):
        for k in ("portfolio", "benchmark", "active", "linear"):
            self.assertAlmostEqual(
                stress(self.book, 100)[k],
                sum(
                    stress(self.book, 100, s)[k]
                    for s in {r["sector"] for r in self.book}
                ),
            )

    def test_bad_inputs(self):
        for shock, sector in [(float("nan"), None), (-11000, None), (100, "Other")]:
            with self.assertRaises(ValueError):
                stress(self.book, shock, sector)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "data.csv"
            source = (HERE / "credit.csv").read_text()
            for old, new in [("45", "44"), ("A,", "B,"), ("400", "nan"), ("25", "-25")]:
                p.write_text(source.replace(old, new, 1))
                with self.assertRaises(ValueError):
                    load(p)

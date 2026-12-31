"""Reprice a synthetic zero-coupon book. Inputs use annual yields and par at maturity."""

import csv
import json
from math import fsum, isclose, isfinite
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent


def load(path):
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows or len({r["issuer"] for r in rows}) != len(rows):
        raise ValueError("Expected one row per issuer")
    for row in rows:
        if not row["issuer"].strip() or not row["sector"].strip():
            raise ValueError("Missing issuer or sector")
        for key in ("years", "yield_bp", "portfolio_pct", "benchmark_pct"):
            row[key] = float(row[key])
            if not isfinite(row[key]):
                raise ValueError("Non-finite input")
        if row["years"] <= 0 or row["yield_bp"] <= -10000:
            raise ValueError("Invalid maturity or yield")
    for col in ("portfolio_pct", "benchmark_pct"):
        if min(r[col] for r in rows) < 0 or not isclose(
            fsum(r[col] for r in rows), 100, rel_tol=0, abs_tol=1e-8
        ):
            raise ValueError("Expected long-only weights totalling 100 percent")
    return rows


def stress(book, shock_bp, sector=None):
    """Instantaneous change in basis points of each book's initial market value."""
    if not isfinite(shock_bp) or (
        sector is not None and sector not in {r["sector"] for r in book}
    ):
        raise ValueError("Invalid shock or unknown sector")
    contributions = {}
    for row in book:
        y = row["yield_bp"] / 10000
        move = shock_bp if sector is None or row["sector"] == sector else 0
        if 1 + y + move / 10000 <= 0:
            raise ValueError("Invalid shocked discount factor")
        effect = 10000 * (((1 + y) / (1 + y + move / 10000)) ** row["years"] - 1)
        contributions[row["issuer"]] = {
            "portfolio": effect * row["portfolio_pct"] / 100,
            "benchmark": effect * row["benchmark_pct"] / 100,
            "linear": -row["years"] * move * row["portfolio_pct"] / (100 * (1 + y)),
        }
    totals = {
        key: fsum(v[key] for v in contributions.values())
        for key in ("portfolio", "benchmark", "linear")
    }
    totals["active"] = totals["portfolio"] - totals["benchmark"]
    return {**totals, "by_issuer": contributions}


def chart(result):
    """Return a paired contribution chart for the bundled widening scenario."""
    items = result["by_issuer"]
    scale = 475 / max(
        abs(v[k]) for v in items.values() for k in ("portfolio", "benchmark")
    )
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 820 435" width="820" height="435">',
        "<title>Loss contribution by issuer under a 100 bp spread widening</title>",
        '<rect width="820" height="435" fill="#f4f7fb" rx="12"/>',
        '<g font-family="Arial, sans-serif" fill="#162e46">',
        '<text x="32" y="45" font-size="26" font-weight="bold">Where does the spread loss come from?</text>',
        '<text x="32" y="79" font-size="18">Synthetic zeros  /  +100 bp across issuers  /  loss in bp of starting value</text>',
    ]
    for j, (key, color) in enumerate(
        [("portfolio", "#00776a"), ("benchmark", "#526fa1")]
    ):
        x = 33 + j * 350
        parts.append(f'<rect x="{x}" y="106" width="14" height="14" fill="{color}"/>')
        parts.append(
            f'<text x="{x + 23}" y="120" font-size="19">{key.title()}   {abs(result[key]):.1f} bp</text>'
        )
        for i, (name, row) in enumerate(items.items()):
            y = 149 + 68 * i + 23 * j
            width = abs(row[key]) * scale
            if j == 0:
                parts.append(
                    f'<text x="33" y="{y + 27}" font-size="19">Issuer {escape(name)}</text>'
                )
            parts.append(
                f'<rect x="147" y="{y}" width="{width:.2f}" height="17" fill="{color}"/>'
            )
            parts.append(
                f'<text x="{158 + width:.2f}" y="{y + 15}" font-size="17">{abs(row[key]):.1f}</text>'
            )
    return "\n".join(parts + ["</g></svg>", ""])


if __name__ == "__main__":
    book = load(HERE / "credit.csv")
    cases = {
        "parallel": stress(book, 100),
        "financials": stress(book, 100, "Financials"),
    }
    print(json.dumps(cases, indent=2, allow_nan=False))
    (HERE / "credit.svg").write_text(chart(cases["parallel"]), encoding="utf-8")

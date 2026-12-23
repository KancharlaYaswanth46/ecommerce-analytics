import json
import sqlite3
import sys
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from ab_test import compare_proportions, holm  # noqa: E402

R = ROOT / "reports"


def make_db(rows):
    con = sqlite3.connect(":memory:")
    pd.DataFrame(rows, columns=["invoice", "stock_code", "description", "quantity", "invoice_date",
                                "price", "customer_id", "country"]).to_sql("raw_lines", con, index=False)
    con.executescript((ROOT / "sql" / "00_clean.sql").read_text())
    return con


def test_cleaning_nets_cancellations_and_drops_fees():
    con = make_db([("1", "12345A", "MUG", 10, "2011-01-05 10:00:00", 2.0, 1, "UK"),
                   ("C2", "12345A", "MUG", -4, "2011-01-06 10:00:00", 2.0, 1, "UK"),
                   ("3", "POST", "POSTAGE", 1, "2011-01-06 10:00:00", 9.0, 1, "UK"),
                   ("4", "12345A", "damaged", -5, "2011-01-07 10:00:00", 0.0, None, "UK")])
    assert con.execute("SELECT COUNT(*), SUM(revenue) FROM lines").fetchone() == (2, 12.0)


def test_growth_uses_previous_month():
    con = make_db([("1", "12345", "A", 1, "2011-01-05 10:00:00", 100.0, 1, "UK"),
                   ("2", "12345", "A", 1, "2011-02-05 10:00:00", 150.0, 1, "UK")])
    df = pd.read_sql((ROOT / "sql" / "01_monthly_growth.sql").read_text(), con)
    assert df["mom_growth_pct"].tolist()[1] == 50.0


def test_rfm_recomputed_with_pandas():
    """Check the SQL result against an independent pandas calculation."""
    db = ROOT / "data" / "retail.db"
    if not db.exists():
        pytest.skip("run load_data.py and analyze.py first")
    lines = pd.read_sql("SELECT * FROM lines WHERE customer_id IS NOT NULL", sqlite3.connect(db))
    buys = lines[lines["is_cancelled"] == 0]
    want = pd.DataFrame({
        "frequency": buys.groupby("customer_id")["invoice"].nunique(),
        "monetary": lines.groupby("customer_id")["revenue"].sum(),
        "recency_days": (pd.Timestamp("2011-12-10") - pd.to_datetime(
            buys.groupby("customer_id")["invoice_date"].max())).dt.days}).dropna()
    want = want[want["monetary"].round(2) > 0]
    got = pd.read_csv(R / "rfm.csv").set_index("customer_id")
    assert set(got.index) == set(want.index)
    want = want.loc[got.index]
    assert (got["frequency"] == want["frequency"]).all()
    assert (got["recency_days"] == want["recency_days"]).all()
    assert (got["monetary"] - want["monetary"]).abs().max() < 0.01


def test_segments_cover_every_customer():
    seg, rfm = pd.read_csv(R / "segments.csv"), pd.read_csv(R / "rfm.csv")
    assert len(seg) == 5 and seg["customers"].sum() == len(rfm) == rfm["customer_id"].nunique()


def test_ab_statistics():
    from scipy.stats import chi2_contingency
    r = compare_proportions(267, 21307, 122, 21306)
    chi = chi2_contingency([[267, 21307 - 267], [122, 21306 - 122]], correction=False)
    assert r["p_value"] == pytest.approx(chi.pvalue, rel=1e-6)
    assert holm([0.04, 0.01]).tolist() == [0.04, 0.02]


def test_app_runs():
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    assert not at.exception
    shown = {m.label: m.value for m in at.metric}
    assert shown["Orders"] == f"{int(json.loads((R / 'summary.json').read_text())['orders']):,}"

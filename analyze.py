"""Run every SQL file and save the results the dashboard uses."""
import json
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "reports"
SEGMENTS = ["Champions", "Loyal", "New or occasional", "At risk", "Lost"]


def main():
    OUT.mkdir(exist_ok=True)
    con = sqlite3.connect(ROOT / "data" / "retail.db")
    con.executescript((ROOT / "sql" / "00_clean.sql").read_text())
    results = {}
    for path in sorted((ROOT / "sql").glob("0[1-9]_*.sql")):
        results[path.stem[3:]] = df = pd.read_sql(path.read_text(), con)
        df.to_csv(OUT / f"{path.stem[3:]}.csv", index=False)

    rfm = results["rfm"]
    seg = rfm.groupby("segment").agg(
        customers=("customer_id", "size"), revenue=("monetary", "sum"),
        median_recency_days=("recency_days", "median"), median_orders=("frequency", "median"),
        median_spend=("monetary", "median")).loc[SEGMENTS]
    seg["customer_share_pct"] = (100 * seg["customers"] / seg["customers"].sum()).round(1)
    seg["revenue_share_pct"] = (100 * seg["revenue"] / seg["revenue"].sum()).round(1)
    seg.round(2).to_csv(OUT / "segments.csv")

    stats = pd.read_sql("SELECT * FROM load_stats", con).iloc[0].astype(int).to_dict()
    stats |= pd.read_sql("""
        SELECT COUNT(*) AS clean_lines, COUNT(DISTINCT CASE WHEN NOT is_cancelled THEN invoice END) AS orders,
               ROUND(SUM(revenue), 2) AS net_revenue,
               ROUND(-SUM(CASE WHEN is_cancelled THEN revenue ELSE 0 END), 2) AS cancelled_revenue,
               ROUND(100.0 * SUM(CASE WHEN customer_id IS NULL THEN revenue ELSE 0 END) / SUM(revenue), 1)
                   AS revenue_without_customer_pct
        FROM lines""", con).iloc[0].to_dict()
    year = pd.read_sql("""
        WITH y AS (SELECT CASE WHEN month < '2010-12' THEN 1 ELSE 2 END AS yr, SUM(revenue) AS revenue
                   FROM lines WHERE month < '2011-12' GROUP BY 1)
        SELECT revenue, 100.0 * (revenue / LAG(revenue) OVER (ORDER BY yr) - 1) AS growth FROM y""", con)
    stats |= {"year1_revenue": float(year.revenue[0]), "year2_revenue": float(year.revenue[1]),
              "year_growth_pct": round(float(year.growth[1]), 1), "rfm_customers": len(rfm)}
    (OUT / "summary.json").write_text(json.dumps(stats, indent=2, default=float))
    con.close()

    print(json.dumps(stats, indent=1, default=float))
    print(seg.round(1).to_string())
    for k, v in results.items():
        if k != "rfm":
            print(k); print(v.to_string(index=False))


if __name__ == "__main__":
    main()

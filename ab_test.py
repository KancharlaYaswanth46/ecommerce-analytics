"""Analyse a real randomized email experiment (Hillstrom, 64,000 customers).

Primary metric, fixed before looking at results: conversion (bought within two
weeks). Each email is compared with "No E-Mail"; p-values are Holm-adjusted
because there are two comparisons.
"""
import json
from math import sqrt
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parent
CONTROL = "No E-Mail"


def compare_proportions(x1, n1, x0, n0):
    """Two-sided two-proportion z-test, with a 95% interval for the difference."""
    p1, p0, pooled = x1 / n1, x0 / n0, (x1 + x0) / (n1 + n0)
    z = (p1 - p0) / sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n0))
    half = 1.96 * sqrt(p1 * (1 - p1) / n1 + p0 * (1 - p0) / n0)
    return {"rate": p1, "control_rate": p0, "difference": p1 - p0,
            "diff_low": p1 - p0 - half, "diff_high": p1 - p0 + half,
            "relative_lift": p1 / p0 - 1, "z": z, "p_value": 2 * stats.norm.sf(abs(z))}


def holm(pvalues):
    p, out, running = np.asarray(pvalues), np.empty(len(pvalues)), 0
    for rank, i in enumerate(np.argsort(p)):
        running = max(running, min(1, (len(p) - rank) * p[i]))
        out[i] = running
    return out


def analyse(df):
    counts = df["segment"].value_counts()
    control = df[df["segment"] == CONTROL]
    report = {"customers": len(df), "groups": counts.to_dict(),
              # Were customers split evenly, and do the groups look alike beforehand?
              "split_check_p": float(stats.chisquare(counts).pvalue),
              "balance": df.groupby("segment")[["recency", "history", "mens", "womens", "newbie"]]
                           .mean().round(3).to_dict("index"),
              "tests": []}
    for name in sorted(set(df["segment"]) - {CONTROL}):
        t = df[df["segment"] == name]
        row = {"email": name} | compare_proportions(
            t["conversion"].sum(), len(t), control["conversion"].sum(), len(control))
        row["visit_rate"], row["control_visit_rate"] = t["visit"].mean(), control["visit"].mean()
        spend = stats.ttest_ind(t["spend"], control["spend"], equal_var=False)
        ci = spend.confidence_interval()
        row |= {"spend": t["spend"].mean(), "control_spend": control["spend"].mean(),
                "spend_diff_low": ci.low, "spend_diff_high": ci.high, "spend_p": spend.pvalue}
        report["tests"].append({k: v if isinstance(v, str) else float(v) for k, v in row.items()})
    for row, p in zip(report["tests"], holm([r["p_value"] for r in report["tests"]])):
        row["p_adjusted"] = float(p)
    return report


def main():
    report = analyse(pd.read_csv(ROOT / "data" / "hillstrom.csv.gz"))
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "ab_test.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()

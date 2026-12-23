"""Streamlit dashboard. Reads the saved results, so it needs no database."""
import json
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

R = Path(__file__).resolve().parent / "reports"
BLUE = "#2a78d6"
SEGMENTS = {
    "Champions": "Bought recently and often. Reward them and offer early access.",
    "Loyal": "Buy regularly. Suggest related products.",
    "New or occasional": "Recent, but few orders. Encourage a second purchase.",
    "At risk": "Used to buy often, but not lately. Try to win them back.",
    "Lost": "Few orders, long ago. Spend little here.",
}

st.set_page_config(page_title="E-commerce Sales Analytics", layout="wide")


@st.cache_data
def load():
    names = ["monthly_growth", "segments", "rfm", "top_products", "repeat_purchase", "countries"]
    return ({n: pd.read_csv(R / f"{n}.csv") for n in names},
            json.loads((R / "summary.json").read_text()), json.loads((R / "ab_test.json").read_text()))


def bars(df, y, x, title, fmt, tooltip, order=None):
    base = alt.Chart(df).encode(
        y=alt.Y(f"{y}:N", sort=order or "-x", title=None, axis=alt.Axis(labelLimit=260)),
        x=alt.X(f"{x}:Q", title=title, axis=alt.Axis(grid=False)), tooltip=tooltip)
    chart = (base.mark_bar(color=BLUE, size=20, cornerRadiusEnd=4)
             + base.mark_text(align="left", dx=5, color="gray").encode(text=alt.Text(f"{x}:Q", format=fmt)))
    return chart.properties(height=alt.Step(34))


data, summary, ab = load()
st.title("E-commerce Sales Analytics")
st.caption("Student project. Sales: UCI Online Retail II, a UK online gift shop, December 2009 to "
           "December 2011. A/B test: the Hillstrom email experiment, which is a different company.")
sales, customers, experiment = st.tabs(["Sales", "Customer segments", "A/B test"])

with sales:
    a, b, c = st.columns(3)
    a.metric("Net revenue", f"£{summary['net_revenue'] / 1e6:.1f}M")
    b.metric("Orders", f"{int(summary['orders']):,}")
    c.metric("Revenue, year 2 vs year 1", f"{summary['year_growth_pct']:+.1f}%")

    m = data["monthly_growth"].copy()
    m["date"] = pd.to_datetime(m["month"])
    st.subheader("Net revenue by month")
    line = alt.Chart(m).encode(
        x=alt.X("date:T", title=None, axis=alt.Axis(format="%b %Y", grid=False)),
        y=alt.Y("revenue:Q", title="Net revenue (£)", axis=alt.Axis(format="~s")),
        tooltip=[alt.Tooltip("date:T", format="%B %Y", title="Month"),
                 alt.Tooltip("revenue:Q", format=",.0f", title="Net revenue (£)"),
                 alt.Tooltip("mom_growth_pct:Q", title="vs last month (%)"),
                 alt.Tooltip("yoy_growth_pct:Q", title="vs last year (%)")])
    st.altair_chart(line.mark_line(color=BLUE, strokeWidth=2) + line.mark_point(
        color=BLUE, filled=True, size=70), width="stretch")
    st.caption("December 2011 is left out because the data stops on the 9th. Revenue is net of cancellations.")
    with st.expander("Monthly table"):
        st.dataframe(m.drop(columns="date"), hide_index=True)

    st.subheader("Top products")
    period = st.radio("Period", data["top_products"]["period"].unique(), index=1, horizontal=True)
    top = data["top_products"].query("period == @period")
    st.altair_chart(bars(top, "description", "revenue", "Net revenue (£)", ",.0f",
                         ["description", alt.Tooltip("revenue:Q", format=",.0f"),
                          alt.Tooltip("units:Q", format=",")]), width="stretch")
    st.subheader("Top countries")
    st.dataframe(data["countries"], hide_index=True, column_config={
        "country": "Country", "customers": "Customers with an ID",
        "revenue": st.column_config.NumberColumn("Net revenue", format="£%.0f"),
        "share_pct": "Share of revenue (%)"})

with customers:
    seg = data["segments"]
    champ = seg.set_index("segment").loc["Champions"]
    st.subheader(f"Champions are {champ.customer_share_pct:.0f}% of customers "
                 f"and bring in {champ.revenue_share_pct:.0f}% of revenue")
    left, right = st.columns(2)
    for col, field, title in [(left, "customer_share_pct", "Share of customers (%)"),
                              (right, "revenue_share_pct", "Share of revenue (%)")]:
        col.altair_chart(bars(seg, "segment", field, title, ".1f",
                              ["segment", alt.Tooltip("customers:Q", format=","),
                               alt.Tooltip(f"{field}:Q", title=title)], list(SEGMENTS)), width="stretch")
    table = seg.assign(action=seg["segment"].map(SEGMENTS))[
        ["segment", "customers", "median_recency_days", "median_orders", "median_spend", "action"]]
    st.dataframe(table, hide_index=True, column_config={
        "median_recency_days": "Days since last order (median)", "median_orders": "Orders (median)",
        "median_spend": st.column_config.NumberColumn("Spend (median)", format="£%.0f"),
        "action": st.column_config.TextColumn("Suggested action", width="large")})
    rep = data["repeat_purchase"].iloc[0]
    st.write(f"**Repeat purchases:** {rep.back_in_30_days_pct:.0f}% of customers ordered again within 30 days "
             f"of their first order in the data, and {rep.back_in_90_days_pct:.0f}% within 90 days.")

    st.subheader("Look up a customer")
    rfm = data["rfm"].set_index("customer_id")
    cid = st.selectbox("Customer ID", rfm.index)
    row = rfm.loc[cid]
    for col, (label, value) in zip(st.columns(4), [
            ("Segment", row.segment), ("Days since last order", f"{row.recency_days}"),
            ("Their orders", f"{row.frequency}"), ("Net spend", f"£{row.monetary:,.0f}")]):
        col.metric(label, value)

with experiment:
    st.subheader("Do marketing emails increase purchases?")
    st.write(f"{ab['customers']:,} past customers were randomly given a men's email, a women's email or no "
             "email. The main measure is the share who bought within two weeks.")
    rows = [{"Group": "No email", "Bought (%)": ab["tests"][0]["control_rate"] * 100}] + [
        {"Group": t["email"], "Bought (%)": t["rate"] * 100} for t in ab["tests"]]
    st.altair_chart(bars(pd.DataFrame(rows), "Group", "Bought (%)", "Customers who bought (%)", ".2f",
                         ["Group", alt.Tooltip("Bought (%):Q", format=".2f")],
                         [r["Group"] for r in rows]), width="stretch")
    st.dataframe(pd.DataFrame([{
        "Email": t["email"], "Increase (percentage points)": f"{t['difference'] * 100:+.2f}",
        "95% interval": f"{t['diff_low'] * 100:+.2f} to {t['diff_high'] * 100:+.2f}",
        "Relative lift": f"{t['relative_lift']:+.0%}",
        "Adjusted p-value": "< 0.0001" if t["p_adjusted"] < 1e-4 else f"{t['p_adjusted']:.4f}",
        "Extra spend per customer": f"${t['spend'] - t['control_spend']:.2f}"} for t in ab["tests"]]),
        hide_index=True)
    st.write("Both emails worked. The relative lifts look large because few people buy without an email "
             "(0.57%), so the increase in percentage points is the fairer number to quote.")
    st.caption("Two-proportion z-tests with Holm adjustment for two comparisons. The groups were the same "
               f"size (split check p = {ab['split_check_p']:.2f}) and alike before the test.")

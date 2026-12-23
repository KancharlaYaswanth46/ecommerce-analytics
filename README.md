# E-commerce Sales Analytics

**Live app:** https://ecommerce-sales-rfm.streamlit.app

SQL analysis of a UK online gift shop, RFM customer segmentation, and the analysis
of a real randomized marketing experiment, shown in a Streamlit dashboard.

## Findings

- **Growth:** net revenue rose 1.9% year on year (£9.16M to £9.33M, December to
  November years). Sales peak every November.
- **Segments:** 5,832 customers in five RFM segments. Champions are 25% of customers
  and 70% of their revenue.
- **Win-back opportunity:** 814 "At risk" customers used to order regularly
  (median 4 orders) but typically have not bought for about a year.
- **A/B test:** both marketing emails raised the share of customers who bought:
  men's email 1.25% vs 0.57% (+0.68 points, 95% CI 0.50 to 0.86, p < 0.0001),
  women's email 0.88% vs 0.57% (+0.31 points, 95% CI 0.15 to 0.47, p = 0.0002).

## Data

- [UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii)
  (Chen, 2019, CC BY 4.0): 1,067,371 invoice lines, December 2009 to December 2011.
- Kevin Hillstrom's MineThatData email experiment: 64,000 customers of a different
  retailer, randomly assigned to two emails or none.

## Method

SQLite with CTEs and window functions. See `sql/`:

| File | What it answers | SQL used |
|---|---|---|
| `00_clean.sql` | Which lines count as sales | filters, derived columns |
| `01_monthly_growth.sql` | Monthly and yearly growth | CTE, `LAG`, moving average |
| `02_rfm.sql` | Customer segments | CTEs, `NTILE`, `CASE` |
| `03_top_products.sql` | Best products per year | `RANK`, `PARTITION BY` |
| `04_repeat_purchase.sql` | How soon customers return | `LEAD`, `ROW_NUMBER` |
| `05_countries.sql` | Revenue by country | window over an aggregate |

Cleaning choices that change the numbers:

- The two Excel sheets overlap for 1-9 December 2010; 22,523 repeated lines removed.
- 11,812 exact duplicate lines removed, assuming they are recording errors.
- Postage, fees and manual adjustments excluded; cancellations subtracted.
- December 2011 is incomplete, so growth figures leave it out.
- 13.6% of revenue has no customer ID. It counts in sales but not in segments.

The A/B test uses two-proportion z-tests with Holm adjustment, plus checks that the
groups were the same size and alike beforehand.

## Run it

Needs Python 3.12. The dashboard reads saved results, so it runs straight away:

    py -3.12 -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python -m streamlit run app.py

To rebuild from the raw data, save the UCI zip as `data/online_retail_ii.zip` and the
[Hillstrom file](https://hillstorm1.s3.us-east-2.amazonaws.com/hillstorm_no_indices.csv.gz)
as `data/hillstrom.csv.gz` (raw data is not included here), then:

    .venv\Scripts\python load_data.py
    .venv\Scripts\python analyze.py
    .venv\Scripts\python ab_test.py
    .venv\Scripts\python -m pytest

"""Load the Online Retail II workbook into a SQLite database.

Reading a million Excel rows takes a few minutes, so the two sheets are read
at the same time and the result is kept in data/retail.db.
"""
import sqlite3
import zipfile
from concurrent.futures import ProcessPoolExecutor
from io import BytesIO
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
ZIP = ROOT / "data" / "online_retail_ii.zip"
DB = ROOT / "data" / "retail.db"


def read_sheet(name):
    with zipfile.ZipFile(ZIP) as z:
        data = BytesIO(z.read("online_retail_II.xlsx"))
    return pd.read_excel(data, sheet_name=name,
                         dtype={"Invoice": str, "StockCode": str, "Description": str})


def main():
    with ProcessPoolExecutor(2) as pool:
        first, second = pool.map(read_sheet, ["Year 2009-2010", "Year 2010-2011"])
    raw = len(first) + len(second)
    # Both sheets contain 1-9 December 2010, so take those days from the second only.
    first = first[first["InvoiceDate"] < "2010-12-01"]
    df = pd.concat([first, second], ignore_index=True)
    overlap = raw - len(df)
    df.columns = ["invoice", "stock_code", "description", "quantity",
                  "invoice_date", "price", "customer_id", "country"]
    before = len(df)
    df = df.drop_duplicates()
    df["customer_id"] = df["customer_id"].astype("Int64")
    df["invoice_date"] = df["invoice_date"].dt.strftime("%Y-%m-%d %H:%M:%S")
    DB.unlink(missing_ok=True)
    con = sqlite3.connect(DB)
    df.to_sql("raw_lines", con, index=False, chunksize=50_000)
    pd.DataFrame([{"raw_rows": raw, "overlap_rows": overlap,
                   "duplicate_rows": before - len(df), "loaded_rows": len(df)}]
                 ).to_sql("load_stats", con, index=False)
    con.commit()
    print(pd.read_sql("select * from load_stats", con).to_string())
    con.close()


if __name__ == "__main__":
    main()

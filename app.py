"""Interactive Streamlit dashboard for the cleaned Amazon India project data."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Amazon India Sales Analytics", layout="wide")
st.title("Amazon India: A Decade of Sales Analytics")
st.caption(
    "Delivered sales use final_amount_inr for Delivered orders. Returned and "
    "Cancelled orders are reported separately. Revenue is not profit."
)

csv_path = st.sidebar.text_input(
    "Cleaned transaction CSV", "output/transactions_cleaned.csv"
).strip()
path = Path(csv_path)
if not path.is_file():
    st.info("Run analysis_pipeline.py first, or enter the path to transactions_cleaned.csv in the sidebar.")
    st.stop()

@st.cache_data(show_spinner="Loading the cleaned transaction data...")
def load_transactions(path_string: str, modified_time: float) -> pd.DataFrame:
    del modified_time  # Included in the cache key so regenerated files reload automatically.
    return pd.read_csv(path_string, low_memory=False, parse_dates=["order_date"])

try:
    df = load_transactions(str(path.resolve()), path.stat().st_mtime)
except Exception as exc:
    st.error(f"Could not load the selected CSV: {exc}")
    st.stop()

required = {
    "transaction_id", "order_date", "order_year", "category", "customer_state",
    "payment_method", "return_status", "final_amount_inr",
}
missing_columns = sorted(required - set(df.columns))
if missing_columns:
    st.error("The selected CSV is missing required columns: " + ", ".join(missing_columns))
    st.stop()

for column in ["is_prime_member", "is_festival_sale"]:
    if column in df:
        df[column] = df[column].astype("string").str.strip().str.lower().map(
            {"true": True, "false": False, "1": True, "0": False}
        ).astype("boolean")

df["order_year"] = pd.to_numeric(df["order_year"], errors="coerce").astype("Int64")
df["final_amount_inr"] = pd.to_numeric(df["final_amount_inr"], errors="coerce")

with st.sidebar:
    st.subheader("Filters")
    years = sorted(df["order_year"].dropna().astype(int).unique().tolist())
    selected_years = st.multiselect("Year", years, default=years)
    categories = sorted(df["category"].dropna().astype(str).unique())
    selected_categories = st.multiselect("Category", categories, default=categories)
    states = sorted(df["customer_state"].dropna().astype(str).unique())
    selected_states = st.multiselect("State", states, default=states)
    payments = sorted(df["payment_method"].dropna().astype(str).unique())
    selected_payments = st.multiselect("Payment method", payments, default=payments)
    statuses = sorted(df["return_status"].dropna().astype(str).unique())
    selected_statuses = st.multiselect("Order status", statuses, default=statuses)
    prime_values = sorted(df["is_prime_member"].dropna().astype(str).unique()) if "is_prime_member" in df else []
    selected_prime = st.multiselect("Prime member", prime_values, default=prime_values)
    festival_values = sorted(df["is_festival_sale"].dropna().astype(str).unique()) if "is_festival_sale" in df else []
    selected_festival = st.multiselect("Festival sale", festival_values, default=festival_values)

mask = (
    df["order_year"].isin(selected_years)
    & df["category"].astype(str).isin(selected_categories)
    & df["customer_state"].astype(str).isin(selected_states)
    & df["payment_method"].astype(str).isin(selected_payments)
    & df["return_status"].astype(str).isin(selected_statuses)
)
if "is_prime_member" in df:
    mask &= df["is_prime_member"].astype(str).isin(selected_prime)
if "is_festival_sale" in df:
    mask &= df["is_festival_sale"].astype(str).isin(selected_festival)
filtered = df.loc[mask].copy()
if filtered.empty:
    st.warning("No rows match the selected filters.")
    st.stop()

status = filtered["return_status"].astype("string").str.strip().str.lower()
delivered = filtered.loc[status.eq("delivered")]
returned = filtered.loc[status.eq("returned")]
cancelled = filtered.loc[status.eq("cancelled")]
sales_inr = delivered["final_amount_inr"].sum()
delivered_orders = delivered["transaction_id"].nunique()
return_rate = len(returned) / max(len(delivered) + len(returned), 1)
avg_order_value = sales_inr / max(delivered_orders, 1)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Delivered sales (INR crore)", f"₹{sales_inr / 10_000_000:,.1f}")
c2.metric("Delivered orders", f"{delivered_orders:,}")
c3.metric("Average order value", f"₹{avg_order_value:,.0f}")
c4.metric("Return rate", f"{return_rate:.1%}")
st.caption(
    f"Filtered rows: {len(filtered):,} | Returned orders: "
    f"{returned['transaction_id'].nunique():,} | Cancelled orders: "
    f"{cancelled['transaction_id'].nunique():,}"
)

quality_path = path.with_name("quality_report.json")
quality = {}
if quality_path.is_file():
    try:
        quality = json.loads(quality_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        quality = {}
ambiguous = quality.get("ambiguous_slash_dates_month_first_assumed", 0)
if ambiguous:
    st.warning(
        f"Date note: {ambiguous:,} slash-formatted dates have both day and month "
        "at 12 or below. They remain month-first by the documented rule; confirm "
        "the source convention before monthly or festival-season conclusions."
    )
category_counts = filtered["category"].value_counts(dropna=False)
if not category_counts.empty and category_counts.iloc[0] / len(filtered) >= 0.95:
    st.info(
        "Category note: this supplied dataset is highly concentrated in one category. "
        "Category comparisons are limited and should not be generalized."
    )

filtered["delivered_sales_inr"] = filtered["final_amount_inr"].where(status.eq("delivered"), 0)
left, right = st.columns(2)
annual = (
    delivered.groupby("order_year", dropna=True)
    .agg(delivered_sales_inr=("final_amount_inr", "sum"), delivered_orders=("transaction_id", "nunique"))
    .reset_index()
)
left.plotly_chart(
    px.line(annual, x="order_year", y="delivered_sales_inr", markers=True,
            title="Delivered sales by year", labels={"order_year": "Year", "delivered_sales_inr": "INR"}),
    width="stretch",
)
category_sales = (
    filtered.groupby("category", dropna=False)["delivered_sales_inr"]
    .sum().reset_index().sort_values("delivered_sales_inr")
)
right.plotly_chart(
    px.bar(category_sales, x="delivered_sales_inr", y="category", orientation="h",
           title="Delivered sales by category", labels={"category": "Category", "delivered_sales_inr": "INR"}),
    width="stretch",
)

left, right = st.columns(2)
payment_mix = (
    filtered.groupby("payment_method", dropna=False)
    .agg(orders=("transaction_id", "nunique"), delivered_sales_inr=("delivered_sales_inr", "sum"))
    .reset_index().sort_values("orders", ascending=False)
)
left.plotly_chart(
    px.bar(payment_mix, x="payment_method", y="orders", title="Orders by payment method",
           labels={"payment_method": "Payment method", "orders": "Distinct orders"}),
    width="stretch",
)
state_sales = (
    filtered.groupby("customer_state", dropna=False)["delivered_sales_inr"]
    .sum().reset_index().nlargest(10, "delivered_sales_inr").sort_values("delivered_sales_inr")
)
right.plotly_chart(
    px.bar(state_sales, x="delivered_sales_inr", y="customer_state", orientation="h",
           title="Top 10 states by delivered sales", labels={"customer_state": "State", "delivered_sales_inr": "INR"}),
    width="stretch",
)

st.subheader("Order status mix")
st.plotly_chart(px.pie(filtered, names="return_status", title="Transactions by status"), width="stretch")

st.subheader("Data quality")
checks = {
    "Rows with missing values": int(filtered.isna().any(axis=1).sum()),
    "Source year conflicts": int(filtered["source_year_mismatch"].fillna(False).astype(bool).sum()) if "source_year_mismatch" in filtered else 0,
    "Non-festival rows with festival name": int((
        filtered["is_festival_sale"].astype("string").str.lower().eq("false")
        & filtered["festival_name"].notna()
    ).sum()) if {"is_festival_sale", "festival_name"} <= set(filtered.columns) else 0,
}
st.json(checks)
st.dataframe(annual, width="stretch", hide_index=True)



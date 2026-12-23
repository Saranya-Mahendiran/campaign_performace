"""Clean data, calculate KPIs, and export analysis tables."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA, OUT = ROOT / "data", ROOT / "outputs"
OUT.mkdir(exist_ok=True)

campaigns = pd.read_csv(DATA / "campaigns.csv")
sales = pd.read_csv(DATA / "sales.csv", parse_dates=["order_date"])
products = pd.read_csv(DATA / "products.csv")
returns = pd.read_csv(DATA / "returns.csv", parse_dates=["return_date"])

# Basic data-quality checks
for name, df in {"campaigns": campaigns, "sales": sales, "products": products, "returns": returns}.items():
    print(f"{name}: rows={len(df)}, duplicate_rows={df.duplicated().sum()}, missing_cells={df.isna().sum().sum()}")

sales = sales.drop_duplicates(subset="order_id")
returns = returns.drop_duplicates(subset="return_id")
sales["revenue"] = pd.to_numeric(sales["revenue"], errors="coerce")
sales = sales.dropna(subset=["campaign_id", "product_id", "revenue", "order_date"])
sales = sales[sales["revenue"] >= 0]

# Campaign metrics
campaign_perf = (sales.groupby("campaign_id", as_index=False)
                 .agg(orders=("order_id", "nunique"),
                      revenue=("revenue", "sum"),
                      units_sold=("quantity", "sum")))
campaign_perf = campaign_perf.merge(campaigns, on="campaign_id", how="left")
campaign_perf["roas"] = (campaign_perf["revenue"] / campaign_perf["spend"]).round(2)
# ROAS is revenue / ad spend; it is not profit-based ROI.
campaign_perf["revenue_minus_spend"] = (campaign_perf["revenue"] - campaign_perf["spend"]).round(2)
campaign_perf = campaign_perf.sort_values("roas", ascending=False)

# Product return metrics: denominator is units sold, return count is return records.
product_sales = (sales.groupby("product_id", as_index=False)
                 .agg(units_sold=("quantity", "sum"), sales_orders=("order_id", "nunique"),
                      gross_revenue=("revenue", "sum")))
return_counts = (returns.groupby("product_id", as_index=False)
                 .agg(return_count=("return_id", "nunique")))
product_perf = (products.merge(product_sales, on="product_id", how="left")
                .merge(return_counts, on="product_id", how="left"))
product_perf[["units_sold","sales_orders","gross_revenue","return_count"]] = (
    product_perf[["units_sold","sales_orders","gross_revenue","return_count"]].fillna(0))
product_perf["return_rate_per_order"] = (
    product_perf["return_count"] / product_perf["sales_orders"].replace(0, pd.NA)
).fillna(0).round(4)
product_perf["return_rate_per_unit_approx"] = (
    product_perf["return_count"] / product_perf["units_sold"].replace(0, pd.NA)
).fillna(0).round(4)

reason_summary = (returns.groupby("return_reason", as_index=False)
                  .agg(returns=("return_id","count"))
                  .sort_values("returns", ascending=False))
monthly = (sales.assign(month=sales["order_date"].dt.to_period("M").astype(str))
           .groupby("month", as_index=False)
           .agg(revenue=("revenue","sum"), orders=("order_id","nunique")))

campaign_perf.to_csv(OUT/"campaign_performance.csv", index=False)
product_perf.to_csv(OUT/"product_return_performance.csv", index=False)
reason_summary.to_csv(OUT/"return_reasons.csv", index=False)
monthly.to_csv(OUT/"monthly_sales_trend.csv", index=False)

print("\nTop campaigns by ROAS:")
print(campaign_perf[["campaign_name","channel","spend","revenue","roas"]].to_string(index=False))
print("\nProducts with highest approximate return rate:")
print(product_perf[["product_name","sales_orders","return_count","return_rate_per_order"]]
      .sort_values("return_rate_per_order", ascending=False).to_string(index=False))
print(f"\nAnalysis files saved to {OUT}")

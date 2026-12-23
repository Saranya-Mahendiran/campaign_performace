"""Generate reproducible synthetic campaign, sales, and returns data."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)
rng = np.random.default_rng(42)

campaigns = pd.DataFrame([
    ["C001", "Spring Search", "Search", 18000],
    ["C002", "Social Discovery", "Social", 15000],
    ["C003", "Email Loyalty", "Email", 6000],
    ["C004", "Display Awareness", "Display", 12000],
    ["C005", "Holiday Retargeting", "Retargeting", 10000],
    ["C006", "Video Launch", "Video", 14000],
], columns=["campaign_id", "campaign_name", "channel", "spend"])
campaigns.to_csv(DATA / "campaigns.csv", index=False)

products = pd.DataFrame([
    ["P001", "Wireless Headphones", "Electronics", 89.99],
    ["P002", "Running Shoes", "Apparel", 74.99],
    ["P003", "Coffee Maker", "Home", 59.99],
    ["P004", "Fitness Tracker", "Electronics", 119.99],
    ["P005", "Backpack", "Accessories", 44.99],
    ["P006", "Yoga Mat", "Fitness", 29.99],
    ["P007", "Winter Jacket", "Apparel", 129.99],
    ["P008", "Blender", "Home", 69.99],
], columns=["product_id", "product_name", "category", "unit_price"])
products.to_csv(DATA / "products.csv", index=False)

n = 1800
campaign_ids = campaigns.campaign_id.to_numpy()
product_ids = products.product_id.to_numpy()
orders = pd.DataFrame({
    "order_id": [f"O{i:05d}" for i in range(1, n+1)],
    "campaign_id": rng.choice(campaign_ids, n, p=[.23,.20,.19,.12,.16,.10]),
    "product_id": rng.choice(product_ids, n),
    "order_date": pd.Timestamp("2025-01-01") + pd.to_timedelta(rng.integers(0, 365, n), unit="D"),
    "quantity": rng.integers(1, 4, n),
})
orders = orders.merge(products[["product_id","unit_price"]], on="product_id", how="left")
orders["revenue"] = (orders.quantity * orders.unit_price).round(2)
orders.drop(columns="unit_price").to_csv(DATA / "sales.csv", index=False)

# Returns are sampled at different probabilities by product/category to create analyzable variation.
return_prob = {"P001":.09, "P002":.16, "P003":.07, "P004":.13,
               "P005":.06, "P006":.04, "P007":.19, "P008":.08}
mask = [rng.random() < return_prob[p] for p in orders.product_id]
returned = orders.loc[mask, ["order_id","product_id"]].copy().reset_index(drop=True)
reason_choices = ["Wrong size", "Damaged", "Not as described", "Changed mind", "Defective"]
returned.insert(0, "return_id", [f"R{i:04d}" for i in range(1, len(returned)+1)])
returned["return_date"] = pd.Timestamp("2025-01-02") + pd.to_timedelta(rng.integers(0, 365, len(returned)), unit="D")
returned["return_reason"] = rng.choice(reason_choices, len(returned), p=[.27,.18,.25,.18,.12])
returned.to_csv(DATA / "returns.csv", index=False)

print(f"Created {len(campaigns)} campaigns, {len(orders)} sales, {len(returned)} returns in {DATA}")

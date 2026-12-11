"""Build 02_EXPLORATORY_DATA_ANALYSIS.ipynb programmatically."""
import nbformat as nbf
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
NB_PATH = BASE_DIR / "02_EXPLORATORY_DATA_ANALYSIS.ipynb"

nb = nbf.v4.new_notebook()
cells = []

cells.append(nbf.v4.new_markdown_cell("""# 02 — Exploratory Data Analysis (EDA): Online Retail II
**Proyek:** Retail Sales & Customer Intelligence System  
**Sumber Data:** `online_retail_II.xlsx` (melalui staging `data/staging/raw_combined.csv` hasil ekstraksi langsung kedua worksheet)  

> **Prinsip Integritas Data:**  
> - Seluruh angka berasal dari data aktual setelah deduplikasi baris identik lintas worksheet (menghindari penghitungan ganda periode 1–9 Des 2010).  
> - Transaksi diklasifikasikan secara transparan: *Valid Sales* (`Quantity > 0`, `Price > 0`, bukan invoice `'C'`), *Cancellations* (invoice diawali `'C'`), dan *Other/Adjustments* (`Quantity < 0` non-`C` atau `Price <= 0`).  
> - Pelanggan dengan `Customer ID` kosong dipertahankan pada analisis penjualan agregat, tetapi dikecualikan dari analisis pelanggan unik.
"""))

cells.append(nbf.v4.new_code_cell("""import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

sns.set_theme(style="whitegrid")
plt.rcParams["figure.dpi"] = 120

df_raw = pd.read_csv("data/staging/raw_combined.csv", low_memory=False)
df_raw["InvoiceDate"] = pd.to_datetime(df_raw["InvoiceDate"])
data_cols = [c for c in df_raw.columns if c != "_source_sheet"]

print(f"Raw rows (gabungan 2 sheet): {len(df_raw):,}")
df = df_raw.drop_duplicates(subset=data_cols).copy()
print(f"Rows setelah deduplikasi identik: {len(df):,} (dihapus {len(df_raw) - len(df):,} duplikat)")

df["Invoice_str"] = df["Invoice"].astype(str).str.strip()
df["StockCode_str"] = df["StockCode"].astype(str).str.strip()
df["Description_clean"] = df["Description"].astype(str).str.strip().where(df["Description"].notna(), np.nan)
df["Is_Cancel"] = df["Invoice_str"].str.startswith("C")
df["Revenue"] = df["Quantity"] * df["Price"]

# Klasifikasi transaksi
cond_valid_sale = (~df["Is_Cancel"]) & (df["Quantity"] > 0) & (df["Price"] > 0)
cond_cancel = df["Is_Cancel"] & (df["Price"] > 0)
cond_neg_non_c = (~df["Is_Cancel"]) & (df["Quantity"] < 0) & (df["Price"] > 0)

df["Tx_Type"] = np.select(
    [cond_valid_sale, cond_cancel, cond_neg_non_c],
    ["Valid Sale", "Cancellation", "Non-C Negative Qty"],
    default="Invalid/Zero/Neg Price"
)
print("\\nDistribusi Tipe Transaksi (setelah deduplikasi):")
print(df["Tx_Type"].value_counts())
"""))

cells.append(nbf.v4.new_markdown_cell("## A. Sales Performance Analysis"))

cells.append(nbf.v4.new_code_cell("""sales_df = df[df["Tx_Type"] == "Valid Sale"].copy()
cancel_df = df[df["Tx_Type"] == "Cancellation"].copy()
non_c_neg_df = df[df["Tx_Type"] == "Non-C Negative Qty"].copy()

gross_sales = sales_df["Revenue"].sum()
cancel_value = cancel_df["Revenue"].sum()  # negatif
non_c_neg_value = non_c_neg_df["Revenue"].sum()  # negatif
net_sales = gross_sales + cancel_value  # Net Sales = Gross Sales - |Cancellations|

total_valid_invoices = sales_df["Invoice_str"].nunique()
total_units_sold = sales_df["Quantity"].sum()
aov = gross_sales / total_valid_invoices

print(f"Gross Sales (Valid Sale)       : £{gross_sales:,.2f}")
print(f"Cancellation Value (Prefix C)  : £{cancel_value:,.2f}")
print(f"Non-C Negative Qty Value       : £{non_c_neg_value:,.2f}")
print(f"Net Sales (Gross + Cancel)     : £{net_sales:,.2f}")
print(f"Total Valid Invoices           : {total_valid_invoices:,}")
print(f"Total Units Sold (Valid Sale)  : {total_units_sold:,}")
print(f"Average Order Value (Gross)    : £{aov:,.2f}")

sales_df["Year"] = sales_df["InvoiceDate"].dt.year
sales_df["YearMonth"] = sales_df["InvoiceDate"].dt.to_period("M").astype(str)

rev_by_year = sales_df.groupby("Year")["Revenue"].agg(["sum", "count"]).rename(columns={"sum": "Gross_Revenue", "count": "Line_Items"})
rev_by_year["Invoices"] = sales_df.groupby("Year")["Invoice_str"].nunique()
print("\\nPerforma Penjualan per Tahun (Valid Sale):")
display(rev_by_year)

monthly = sales_df.groupby("YearMonth").agg(
    Gross_Revenue=("Revenue", "sum"),
    Invoices=("Invoice_str", "nunique"),
    Units=("Quantity", "sum")
).reset_index()
monthly["AOV"] = monthly["Gross_Revenue"] / monthly["Invoices"]

fig, ax = plt.subplots(figsize=(12, 4.5))
ax.plot(monthly["YearMonth"], monthly["Gross_Revenue"], marker="o", color="#2E5A88", linewidth=2)
ax.set_title("Tren Gross Revenue Bulanan (Des 2009 – Des 2011)", fontsize=12, fontweight="bold")
ax.set_xlabel("Bulan")
ax.set_ylabel("Gross Revenue (£)")
plt.xticks(rotation=45, ha="right", fontsize=8)
plt.tight_layout()
plt.show()
"""))

cells.append(nbf.v4.new_markdown_cell("""### Interpretasi Bisnis — Sales Performance
- Pola musiman terlihat jelas dengan puncak penjualan pada kuartal keempat (Oktober–November 2010 dan Oktober–November 2011), sementara Desember 2011 hanya mencakup data hingga tanggal 9 Desember 2011.
- Pembatalan (`Cancellation` dengan prefix `C`) mengurangi nilai Gross Sales secara signifikan sehingga pemisahan *Gross Sales* vs *Net Sales* krusial untuk pelaporan manajemen.
"""))

cells.append(nbf.v4.new_markdown_cell("## B. Product Performance Analysis"))

cells.append(nbf.v4.new_code_cell("""desc_map = (
    sales_df.dropna(subset=["Description_clean"])
    .groupby(["StockCode_str", "Description_clean"])
    .size()
    .reset_index(name="cnt")
    .sort_values(["StockCode_str", "cnt"], ascending=[True, False])
    .drop_duplicates("StockCode_str")
    .set_index("StockCode_str")["Description_clean"]
)

prod_perf = sales_df.groupby("StockCode_str").agg(
    Revenue=("Revenue", "sum"),
    Quantity=("Quantity", "sum"),
    Unique_Invoices=("Invoice_str", "nunique")
).reset_index()
prod_perf["Description"] = prod_perf["StockCode_str"].map(desc_map).fillna("N/A")
prod_perf["Revenue_Share_Pct"] = prod_perf["Revenue"] / prod_perf["Revenue"].sum() * 100

top10_rev = prod_perf.sort_values("Revenue", ascending=False).head(10)
top10_qty = prod_perf.sort_values("Quantity", ascending=False).head(10)
top10_inv = prod_perf.sort_values("Unique_Invoices", ascending=False).head(10)
bottom10_rev = prod_perf.sort_values("Revenue", ascending=True).head(10)

print("Top 10 Products by Revenue:")
display(top10_rev[["StockCode_str", "Description", "Revenue", "Quantity", "Unique_Invoices", "Revenue_Share_Pct"]])

print("\\nTop 10 Products by Quantity:")
display(top10_qty[["StockCode_str", "Description", "Quantity", "Revenue", "Unique_Invoices"]])

print("\\nBottom 10 Products by Revenue:")
display(bottom10_rev[["StockCode_str", "Description", "Revenue", "Quantity", "Unique_Invoices"]])

fig, axes = plt.subplots(1, 2, figsize=(14, 5))
t_rev = top10_rev.iloc[::-1]
axes[0].barh(t_rev["StockCode_str"] + " | " + t_rev["Description"].str.slice(0, 22), t_rev["Revenue"], color="#2E5A88")
axes[0].set_title("Top 10 Produk Berdasarkan Gross Revenue (£)", fontsize=11, fontweight="bold")
axes[0].set_xlabel("Revenue (£)")

t_qty = top10_qty.iloc[::-1]
axes[1].barh(t_qty["StockCode_str"] + " | " + t_qty["Description"].str.slice(0, 22), t_qty["Quantity"], color="#4A6FA5")
axes[1].set_title("Top 10 Produk Berdasarkan Quantity Terjual", fontsize=11, fontweight="bold")
axes[1].set_xlabel("Total Quantity")
plt.tight_layout()
plt.show()
"""))

cells.append(nbf.v4.new_markdown_cell("## C. Geographic Performance Analysis"))

cells.append(nbf.v4.new_code_cell("""geo_perf = sales_df.groupby("Country").agg(
    Revenue=("Revenue", "sum"),
    Orders=("Invoice_str", "nunique"),
    Unique_Customers=("Customer ID", "nunique"),
    Units=("Quantity", "sum")
).reset_index()
geo_perf["AOV"] = geo_perf["Revenue"] / geo_perf["Orders"]
geo_perf["Revenue_Share_Pct"] = geo_perf["Revenue"] / geo_perf["Revenue"].sum() * 100
geo_perf = geo_perf.sort_values("Revenue", ascending=False)

print("Top 15 Countries by Gross Revenue:")
display(geo_perf.head(15))

uk_rev = geo_perf.loc[geo_perf["Country"] == "United Kingdom", "Revenue"].sum()
non_uk_rev = geo_perf.loc[geo_perf["Country"] != "United Kingdom", "Revenue"].sum()
print(f"United Kingdom Revenue : £{uk_rev:,.2f} ({uk_rev / geo_perf['Revenue'].sum() * 100:.2f}%)")
print(f"Non-UK Revenue         : £{non_uk_rev:,.2f} ({non_uk_rev / geo_perf['Revenue'].sum() * 100:.2f}%)")

fig, ax = plt.subplots(figsize=(10, 5))
top_geo = geo_perf.head(10).iloc[::-1]
ax.barh(top_geo["Country"], top_geo["Revenue"], color="#2E5A88")
ax.set_title("Top 10 Negara Berdasarkan Gross Revenue (£)", fontsize=12, fontweight="bold")
ax.set_xlabel("Gross Revenue (£)")
plt.tight_layout()
plt.show()
"""))

cells.append(nbf.v4.new_markdown_cell("## D. Customer Analytics (Identified Customers Only)"))

cells.append(nbf.v4.new_code_cell("""cust_sales = sales_df[sales_df["Customer ID"].notna()].copy()
cust_sales["Customer ID"] = cust_sales["Customer ID"].astype(int)

cust_agg = cust_sales.groupby("Customer ID").agg(
    Revenue=("Revenue", "sum"),
    Order_Frequency=("Invoice_str", "nunique"),
    Total_Units=("Quantity", "sum")
).reset_index()

print(f"Identified Unique Customers (Valid Sale): {len(cust_agg):,}")
print(f"Revenue from Identified Customers       : £{cust_agg['Revenue'].sum():,.2f} ({cust_agg['Revenue'].sum() / gross_sales * 100:.2f}% of Gross Sales)")
print(f"Average Monetary Value per Customer     : £{cust_agg['Revenue'].mean():,.2f}")
print(f"Median Monetary Value per Customer      : £{cust_agg['Revenue'].median():,.2f}")
print(f"Average Order Frequency per Customer    : {cust_agg['Order_Frequency'].mean():.2f}")
print(f"Median Order Frequency per Customer     : {cust_agg['Order_Frequency'].median():.2f}")

print("\\nTop 10 High-Value Customers (Gross Revenue):")
display(cust_agg.sort_values("Revenue", ascending=False).head(10))

fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
freq_clip = cust_agg["Order_Frequency"].clip(upper=20)
axes[0].hist(freq_clip, bins=20, color="#4A6FA5", edgecolor="white")
axes[0].set_title("Distribusi Frekuensi Order Pelanggan (Clipped <=20)", fontsize=11, fontweight="bold")
axes[0].set_xlabel("Jumlah Invoice Unik")
axes[0].set_ylabel("Jumlah Pelanggan")

rev_clip = cust_agg["Revenue"].clip(upper=cust_agg["Revenue"].quantile(0.95))
axes[1].hist(rev_clip, bins=30, color="#2E5A88", edgecolor="white")
axes[1].set_title("Distribusi Revenue per Pelanggan (<=95th Percentile)", fontsize=11, fontweight="bold")
axes[1].set_xlabel("Gross Revenue (£)")
axes[1].set_ylabel("Jumlah Pelanggan")
plt.tight_layout()
plt.show()
"""))

nb["cells"] = cells
nb["metadata"] = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python", "version": "3.13"}
}

with open(NB_PATH, "w", encoding="utf-8") as f:
    nbf.write(nb, f)
print(f"Created notebook: {NB_PATH}")

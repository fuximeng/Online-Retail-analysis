"""清洗 Online Retail 数据并导出交易明细。"""

from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
RAW_DATA_PATH = BASE_DIR / "data" / "raw" / "Online_Retail.csv"
CLEANED_DATA_PATH = BASE_DIR / "data" / "processed" / "cleaned_transactions.csv"
NON_PRODUCT_CODES = {"POST", "DOT", "M", "BANK CHARGES", "D", "CRUK", "S", "PADS", "C2"}

if not RAW_DATA_PATH.exists():
    raise FileNotFoundError(f"找不到原始数据文件: {RAW_DATA_PATH}")

CLEANED_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
transactions = pd.read_csv(RAW_DATA_PATH, encoding="ISO-8859-1")
original_count = len(transactions)
transactions = transactions.drop_duplicates().copy()
print(f"原始行数: {original_count:,} | 去重后行数: {len(transactions):,} | 删除重复行: {original_count-len(transactions):,}")

transactions["InvoiceNo"] = transactions["InvoiceNo"].astype(str).str.strip()
transactions["StockCode"] = transactions["StockCode"].astype(str).str.strip()
transactions["Description"] = transactions["Description"].fillna("Unknown").astype(str).str.strip()
transactions["Country"] = transactions["Country"].fillna("Unknown").astype(str).str.strip()

print("=" * 55)
print("数据质量诊断")
print("=" * 55)
print(f"去重后总行数: {len(transactions):,}")
print(f"缺失 CustomerID 行数: {transactions['CustomerID'].isna().sum():,}")
print(f"缺失 Description 行数: {transactions['Description'].isna().sum():,}")
print(f"取消订单明细行数: {transactions['InvoiceNo'].str.startswith('C').sum():,}")
print(f"非正数量行数: {(transactions['Quantity'] <= 0).sum():,}")
print(f"负数单价行数: {(transactions['UnitPrice'] < 0).sum():,}")
print(f"零单价行数: {(transactions['UnitPrice'] == 0).sum():,}")

transactions = transactions[~transactions["InvoiceNo"].str.startswith("C")]
transactions = transactions[(transactions["UnitPrice"] > 0) & (transactions["Quantity"] > 0)]
transactions = transactions[transactions["CustomerID"].notna()].copy()
transactions["CustomerID"] = transactions["CustomerID"].astype(int)

parsed_dates = pd.to_datetime(transactions["InvoiceDate"], format="%m/%d/%y %H:%M", errors="coerce")
bad_dates = parsed_dates.isna()
if bad_dates.any():
    print(f"警告: {bad_dates.sum():,} 行日期格式异常，尝试自动解析")
    parsed_dates.loc[bad_dates] = pd.to_datetime(transactions.loc[bad_dates, "InvoiceDate"], errors="coerce")
transactions["InvoiceDate"] = parsed_dates
invalid_date_rows = transactions["InvoiceDate"].isna().sum()
if invalid_date_rows:
    print(f"剔除无法解析日期的行数: {invalid_date_rows:,}")
    transactions = transactions[transactions["InvoiceDate"].notna()].copy()

transactions["Sales"] = (transactions["Quantity"] * transactions["UnitPrice"]).round(2)
special_rows = transactions[transactions["StockCode"].str.upper().isin(NON_PRODUCT_CODES)]
if not special_rows.empty:
    special_sales = special_rows["Sales"].sum()
    print(f"提示: 特殊编码 {len(special_rows):,} 行，金额 {special_sales:,.2f}")

columns = ["InvoiceNo", "StockCode", "Description", "Quantity", "InvoiceDate", "UnitPrice", "CustomerID", "Country", "Sales"]
cleaned_transactions = transactions[columns].sort_values(["InvoiceDate", "InvoiceNo"]).reset_index(drop=True)
cleaned_transactions.to_csv(CLEANED_DATA_PATH, index=False, encoding="utf-8-sig")
print(f"清洗完成: {CLEANED_DATA_PATH}")
print(f"清洗后行数: {len(cleaned_transactions):,}")
print(f"独立客户数: {cleaned_transactions['CustomerID'].nunique():,}")
print(f"独立订单数: {cleaned_transactions['InvoiceNo'].nunique():,}")
print(f"总销售额: {cleaned_transactions['Sales'].sum():,.2f}")

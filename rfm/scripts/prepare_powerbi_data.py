"""生成 Power BI 使用的 RFM 和 Cohort 数据表。"""

from pathlib import Path
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_PATH = BASE_DIR / "data" / "processed" / "cleaned_transactions.csv"
OUTPUT_DIR = BASE_DIR / "data" / "processed" / "powerbi"

if not INPUT_PATH.exists():
    raise FileNotFoundError(f"找不到清洗后的交易文件: {INPUT_PATH}，请先运行 clean.py")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
transactions = pd.read_csv(INPUT_PATH, encoding="utf-8-sig")
transactions["InvoiceDate"] = pd.to_datetime(transactions["InvoiceDate"])
transactions["CustomerID"] = transactions["CustomerID"].astype(int).astype(str)
transactions["OrderMonthPeriod"] = transactions["InvoiceDate"].dt.to_period("M")
transactions["InvoiceMonth"] = transactions["OrderMonthPeriod"].astype(str)
transactions["Sales"] = transactions["Sales"].round(2)
snapshot_date = transactions["InvoiceDate"].max() + pd.Timedelta(days=1)

# 汇总每位客户的 RFM 和基础行为指标
primary_country = (transactions.groupby(["CustomerID", "Country"])["InvoiceNo"].nunique().reset_index(name="OrderCount").sort_values(["CustomerID", "OrderCount", "Country"], ascending=[True, False, True]).drop_duplicates("CustomerID")[["CustomerID", "Country"]])
rfm = transactions.groupby("CustomerID").agg(Recency=("InvoiceDate", lambda dates: (snapshot_date-dates.max()).days), Frequency=("InvoiceNo", "nunique"), Monetary=("Sales", "sum"), TotalQuantity=("Quantity", "sum"), FirstPurchaseDate=("InvoiceDate", "min"), LastPurchaseDate=("InvoiceDate", "max")).reset_index()
rfm = rfm.merge(primary_country, on="CustomerID", how="left")
rfm["FirstPurchaseMonth"] = rfm["FirstPurchaseDate"].dt.to_period("M").astype(str)
rfm["ActiveSpanDays"] = (rfm["LastPurchaseDate"]-rfm["FirstPurchaseDate"]).dt.days
rfm["AOV"] = (rfm["Monetary"]/rfm["Frequency"]).round(2)
order_dates = transactions[["CustomerID", "InvoiceNo", "InvoiceDate"]].drop_duplicates(["CustomerID", "InvoiceNo"]).sort_values(["CustomerID", "InvoiceDate"])
order_dates["PreviousDate"] = order_dates.groupby("CustomerID")["InvoiceDate"].shift(1)
order_dates["IntervalDays"] = (order_dates["InvoiceDate"]-order_dates["PreviousDate"]).dt.total_seconds()/86400
interval_summary = order_dates.groupby("CustomerID")["IntervalDays"].agg(AvgIntervalDays="mean", MedianIntervalDays="median").round(1).reset_index()
rfm = rfm.merge(interval_summary, on="CustomerID", how="left")
rfm["IsRepeatBuyer"] = np.where(rfm["Frequency"] >= 2, "复购客户", "单次购买")
rfm["R_Score"] = pd.qcut(rfm["Recency"].rank(method="first"), 5, labels=[5,4,3,2,1]).astype(int)
rfm["F_Score"] = pd.qcut(rfm["Frequency"].rank(method="first"), 5, labels=[1,2,3,4,5]).astype(int)
rfm["M_Score"] = pd.qcut(np.log1p(rfm["Monetary"]).rank(method="first"), 5, labels=[1,2,3,4,5]).astype(int)
rfm["RFM_TotalScore"] = rfm["R_Score"]+rfm["F_Score"]+rfm["M_Score"]

def_is_high = rfm["R_Score"] >= 4
frequency_is_high = rfm["F_Score"] >= 4
monetary_is_high = rfm["M_Score"] >= 4
segment_conditions = [def_is_high & frequency_is_high & monetary_is_high, def_is_high & ~frequency_is_high & monetary_is_high, ~def_is_high & frequency_is_high & monetary_is_high, ~def_is_high & ~frequency_is_high & monetary_is_high, def_is_high & frequency_is_high & ~monetary_is_high, def_is_high & ~frequency_is_high & ~monetary_is_high, ~def_is_high & frequency_is_high & ~monetary_is_high]
segment_names = ["重要价值客户", "重要发展客户", "重要保持客户", "重要挽留客户", "一般价值客户", "一般发展客户", "一般保持客户"]
rfm["Segment"] = np.select(segment_conditions, segment_names, default="流失客户")
segment_order = {name: index for index, name in enumerate(["重要价值客户", "重要发展客户", "重要保持客户", "重要挽留客户", "一般价值客户", "一般发展客户", "一般保持客户", "流失客户"], start=1)}
rfm["SegmentOrder"] = rfm["Segment"].map(segment_order)
rfm["RetentionAction"] = rfm["Segment"].map({"重要价值客户":"VIP权益与新品体验", "重要发展客户":"复购券与组合推荐", "重要保持客户":"流失预警与客服回访", "重要挽留客户":"召回优惠与原因调研", "一般价值客户":"交叉销售提升客单价", "一般发展客户":"首购后定期触达", "一般保持客户":"自动化活动提醒", "流失客户":"低成本促销触达"})
rfm["Monetary"] = rfm["Monetary"].round(2)
rfm.to_csv(OUTPUT_DIR / "rfm_customers.csv", index=False, encoding="utf-8-sig")

segment_summary = rfm.groupby(["SegmentOrder", "Segment", "RetentionAction"]).agg(Customers=("CustomerID", "count"), RepeatCustomers=("IsRepeatBuyer", lambda values: (values == "复购客户").sum()), TotalSales=("Monetary", "sum"), AvgRecency=("Recency", "mean"), AvgFrequency=("Frequency", "mean"), AvgMonetary=("Monetary", "mean"), AvgAOV=("AOV", "mean"), MedianIntervalDays=("MedianIntervalDays", "median")).reset_index().sort_values("SegmentOrder")
segment_summary["CustomerShare"] = (segment_summary["Customers"]/len(rfm)).round(4)
segment_summary["SalesShare"] = (segment_summary["TotalSales"]/rfm["Monetary"].sum()).round(4)
segment_summary["RepeatRate"] = (segment_summary["RepeatCustomers"]/segment_summary["Customers"]).round(4)
segment_summary.to_csv(OUTPUT_DIR / "rfm_segment_summary.csv", index=False, encoding="utf-8-sig")

transactions["CohortMonthPeriod"] = transactions.groupby("CustomerID")["OrderMonthPeriod"].transform("min")
transactions["CohortMonth"] = transactions["CohortMonthPeriod"].astype(str)
transactions["CohortIndex"] = (transactions["OrderMonthPeriod"].dt.year-transactions["CohortMonthPeriod"].dt.year)*12 + transactions["OrderMonthPeriod"].dt.month-transactions["CohortMonthPeriod"].dt.month
transactions = transactions.merge(rfm[["CustomerID", "Segment"]], on="CustomerID", how="left")
transaction_columns = ["InvoiceNo", "StockCode", "Description", "Quantity", "InvoiceDate", "InvoiceMonth", "UnitPrice", "CustomerID", "Country", "Sales", "CohortMonth", "CohortIndex", "Segment"]
transactions[transaction_columns].to_csv(OUTPUT_DIR / "transactions.csv", index=False, encoding="utf-8-sig")

cohort = transactions.groupby(["CohortMonth", "CohortIndex"]).agg(ActiveUsers=("CustomerID", "nunique"), ActiveRevenue=("Sales", "sum"), ActiveOrders=("InvoiceNo", "nunique")).reset_index()
cohort_sizes = cohort[cohort["CohortIndex"] == 0][["CohortMonth", "ActiveUsers", "ActiveRevenue"]].rename(columns={"ActiveUsers":"CohortSize", "ActiveRevenue":"CohortRevenue"})
cohort = cohort.merge(cohort_sizes, on="CohortMonth", how="left")
cohort["RetentionRate"] = (cohort["ActiveUsers"]/cohort["CohortSize"]).round(4)
cohort["RevenueRetentionRate"] = (cohort["ActiveRevenue"]/cohort["CohortRevenue"]).round(4)
cohort.to_csv(OUTPUT_DIR / "cohort_retention.csv", index=False, encoding="utf-8-sig")

segment_cohort = transactions.groupby(["Segment", "CohortIndex"]).agg(ActiveUsers=("CustomerID", "nunique"), ActiveRevenue=("Sales", "sum")).reset_index()
segment_sizes = segment_cohort[segment_cohort["CohortIndex"] == 0][["Segment", "ActiveUsers"]].rename(columns={"ActiveUsers":"SegmentCohortSize"})
segment_cohort = segment_cohort.merge(segment_sizes, on="Segment", how="left")
segment_cohort["RetentionRate"] = (segment_cohort["ActiveUsers"]/segment_cohort["SegmentCohortSize"]).round(4)
segment_cohort["SegmentOrder"] = segment_cohort["Segment"].map(segment_order)
segment_cohort.to_csv(OUTPUT_DIR / "cohort_retention_by_segment.csv", index=False, encoding="utf-8-sig")

print(f"分析参考日期: {snapshot_date}")
print(f"数据已导出至: {OUTPUT_DIR}")
print(f"交易行数: {len(transactions):,}；客户数: {len(rfm):,}；RFM 分层数: {len(segment_summary)}")
print(f"整体复购率: {(rfm['Frequency'] >= 2).mean():.2%}")
print(f"平均次月留存率: {cohort.loc[cohort['CohortIndex'] == 1, 'RetentionRate'].mean():.2%}")

# 零售交易分析与客户价值评估

基于 Online Retail 交易数据的零售经营分析项目。项目从交易明细出发，完成数据清洗、经营指标汇总、RFM 客户分层和 Cohort 留存分析，并导出可供 Power BI 使用的数据表。

## 项目内容

- **零售经营分析**：统计月度销售表现、商品与国家表现、订单明细、星期及小时交易规律，以及退货和取消记录。
- **RFM 客户分析**：计算客户最近消费时间（Recency）、消费频次（Frequency）和消费金额（Monetary），生成分层、客户汇总和建议触达动作。
- **Cohort 留存分析**：按客户首次购买月份划分群组，计算各月份的活跃客户、订单、销售额及留存率，并按 RFM 分层观察留存。
- **Power BI 数据准备**：将分析结果整理为 CSV，供 Power BI 建模和可视化使用；仓库中也包含现有 `.pbix` 文件。

## 目录结构

```text
.
├── README.md
├── 零售经营分析与客户价值评估/
│   ├── retail_operations_analysis.py
│   └── outputs/                         # 经营分析导出表
└── rfm/
    ├── clean.py                        # 清洗交易明细
    ├── scripts/
    │   └── prepare_powerbi_data.py     # 生成 RFM 与 Cohort 数据表
    └── data/
        ├── raw/                        # 原始数据
        └── processed/                  # 清洗结果及 Power BI 数据
```

## 环境要求

- Python 3.9 或更高版本
- pandas
- numpy（用于 RFM 分析）
- Power BI Desktop（可选，用于查看或继续编辑 `.pbix` 文件）

安装 Python 依赖：

```bash
pip install pandas numpy
```

## 运行方式

请在项目根目录运行以下命令。经营分析脚本读取 `rfm/data/raw/Online_Retail.csv`，因此需要先准备好该文件。

```bash
# 清洗交易数据，生成 rfm/data/processed/cleaned_transactions.csv
python rfm/clean.py

# 生成 RFM 客户、分层汇总和 Cohort 留存数据
python rfm/scripts/prepare_powerbi_data.py

# 生成月度、商品、国家、时间段、退货取消及订单分析表
python "零售经营分析与客户价值评估/retail_operations_analysis.py"
```

## 主要输出

### 经营分析（`零售经营分析与客户价值评估/outputs/`）

| 文件 | 内容 |
| --- | --- |
| `monthly_performance.csv` | 月度销售额、订单数、客户数、客单价和销量 |
| `product_performance.csv` | 商品销售额、销量、订单数及销售国家数 |
| `country_performance.csv` | 国家维度销售表现 |
| `weekday_hour_pattern.csv` | 星期及小时维度的交易表现 |
| `returns_cancellations.csv` | 退货与取消记录的月度汇总 |
| `order_summary.csv` | 订单级汇总 |
| `order_product_lines.csv` | 订单商品行汇总 |

### RFM 与 Cohort（`rfm/data/processed/powerbi/`）

| 文件 | 内容 |
| --- | --- |
| `transactions.csv` | 带有 Cohort 和 RFM 分层字段的交易明细 |
| `rfm_customers.csv` | 客户级 RFM 指标、分数及分层 |
| `rfm_segment_summary.csv` | 客户分层规模、销售贡献及复购概况 |
| `cohort_retention.csv` | 各 Cohort 月份的整体留存指标 |
| `cohort_retention_by_segment.csv` | RFM 分层维度的 Cohort 留存指标 |

## 分析口径

- 经营分析先删除重复行，并将取消发票、非正数量或非正单价记录排除在正向销售指标之外；退货和取消记录单独汇总。
- RFM 清洗会排除取消订单、非正数量、非正单价以及缺少客户编号的记录。销售额按 `Quantity × UnitPrice` 计算。
- RFM 分数按客户在当前数据集中的分位排名计算；参考日期取数据中最后一笔交易日期的次日。
- Cohort 以客户首次购买月份为起点，按月计算后续活跃情况。

## 数据说明

原始数据文件应放在 `rfm/data/raw/Online_Retail.csv`。如通过 GitHub 分享项目，请确认数据集的来源、许可和再分发条件允许公开；不便公开时，可从仓库中移除原始数据文件，并在此处补充获取说明。派生 CSV 和 `.pbix` 文件也可能较大，可按仓库体积需求选择是否纳入版本管理。

## 技术栈

Python、pandas、NumPy、CSV、Power BI

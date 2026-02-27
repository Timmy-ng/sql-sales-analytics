# Multi-Region Sales Analytics Pipeline

A Python + SQL pipeline that loads multi-region sales data into SQLite, runs 11 analytical queries, and exports an automated summary report.

## What It Does

- Ingests ~200 rows of Southeast US sales data from CSV
- Builds an in-memory SQLite database
- Runs analytical queries covering revenue trends, rep performance, customer segmentation, YoY growth, seasonal patterns, and more
- Prints formatted results to the console
- Exports a month/region/category summary CSV for further analysis or dashboarding

## Queries Included

1. Total revenue by region
2. Top 10 products by revenue per region
3. Monthly revenue trends
4. Quarterly revenue trends
5. Sales rep performance rankings
6. Year-over-year growth by region
7. Customer segmentation by purchase frequency
8. Seasonal patterns (peak months)
9. Average order value by product category
10. Top 10 states by revenue
11. Product category mix by region

## Usage

```bash
python main.py
```

Output prints to the console. A summary CSV is written to `data/summary_report.csv`.

## Requirements

- Python 3.8+
- `sqlite3` (standard library)
- `pandas` (optional, for extending the pipeline)

```bash
pip install -r requirements.txt
```

## Project Structure

```
sql-sales-analytics/
  main.py              # Pipeline script (~250 lines)
  requirements.txt     # Dependencies
  data/
    sales_data.csv     # Sample dataset (~200 rows)
    summary_report.csv # Generated after running main.py
```

## Tech Stack

- **Python** - data loading, formatting, report export
- **SQL (SQLite)** - all analytical queries (CTEs, window logic, aggregations)
- **CSV** - input/output data format

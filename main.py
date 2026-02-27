"""
Multi-Region Sales Analytics Pipeline
--------------------------------------
Loads multi-region sales data into SQLite, runs analytical queries,
and generates automated summary reports.

Author: Timmy Nguyen
"""

import sqlite3
import csv
import os
from datetime import datetime

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
DB_PATH = ":memory:"
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
CSV_INPUT = os.path.join(DATA_DIR, "sales_data.csv")
REPORT_OUTPUT = os.path.join(DATA_DIR, "summary_report.csv")


def create_table(conn):
    """Create the sales table with appropriate column types."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS sales (
            order_id      INTEGER PRIMARY KEY,
            order_date    TEXT,
            region        TEXT,
            state         TEXT,
            product_cat   TEXT,
            product       TEXT,
            quantity      INTEGER,
            unit_price    REAL,
            sales_rep     TEXT,
            customer_id   TEXT
        )
    """)
    conn.commit()


def load_csv(conn, filepath):
    """Read the CSV file and insert every row into the sales table."""
    with open(filepath, newline="") as f:
        reader = csv.DictReader(f)
        rows = []
        for r in reader:
            rows.append((
                int(r["OrderID"]),
                r["OrderDate"],
                r["Region"],
                r["State"],
                r["ProductCategory"],
                r["Product"],
                int(r["Quantity"]),
                float(r["UnitPrice"]),
                r["SalesRep"],
                r["CustomerID"],
            ))
    conn.executemany(
        "INSERT INTO sales VALUES (?,?,?,?,?,?,?,?,?,?)", rows
    )
    conn.commit()
    return len(rows)


def print_section(title):
    """Print a formatted section header."""
    width = 64
    print(f"\n{'=' * width}")
    print(f"  {title}")
    print(f"{'=' * width}")


def print_rows(headers, rows):
    """Print query results in a clean column layout."""
    col_widths = [len(h) for h in headers]
    str_rows = []
    for row in rows:
        converted = [str(v) for v in row]
        str_rows.append(converted)
        for i, v in enumerate(converted):
            col_widths[i] = max(col_widths[i], len(v))

    fmt = "  ".join(f"{{:<{w}}}" for w in col_widths)
    print(fmt.format(*headers))
    print("  ".join("-" * w for w in col_widths))
    for r in str_rows:
        print(fmt.format(*r))


# ---------------------------------------------------------------------------
# Analytical Queries
# ---------------------------------------------------------------------------

QUERIES = {}

# 1. Total revenue overview
QUERIES["Total Revenue by Region"] = """
    SELECT region,
           printf('$%,.2f', SUM(quantity * unit_price)) AS revenue,
           SUM(quantity) AS units_sold,
           COUNT(DISTINCT customer_id) AS customers
    FROM sales
    GROUP BY region
    ORDER BY SUM(quantity * unit_price) DESC
"""

# 2. Top 10 products by revenue per region
QUERIES["Top 10 Products by Revenue (per Region)"] = """
    SELECT region, product, product_cat,
           printf('$%,.2f', SUM(quantity * unit_price)) AS revenue,
           SUM(quantity) AS qty
    FROM sales
    GROUP BY region, product
    ORDER BY region, SUM(quantity * unit_price) DESC
    LIMIT 10
"""

# 3. Monthly revenue trends
QUERIES["Monthly Revenue Trends"] = """
    SELECT substr(order_date, 1, 7) AS month,
           printf('$%,.2f', SUM(quantity * unit_price)) AS revenue,
           COUNT(*) AS orders
    FROM sales
    GROUP BY month
    ORDER BY month
"""

# 4. Quarterly revenue trends
QUERIES["Quarterly Revenue Trends"] = """
    SELECT substr(order_date, 1, 4) AS year,
           'Q' || ((CAST(substr(order_date, 6, 2) AS INTEGER) - 1) / 3 + 1) AS quarter,
           printf('$%,.2f', SUM(quantity * unit_price)) AS revenue
    FROM sales
    GROUP BY year, quarter
    ORDER BY year, quarter
"""

# 5. Sales rep performance rankings
QUERIES["Sales Rep Performance Rankings"] = """
    SELECT sales_rep,
           COUNT(*) AS total_orders,
           printf('$%,.2f', SUM(quantity * unit_price)) AS total_revenue,
           printf('$%,.2f', AVG(quantity * unit_price)) AS avg_order_value,
           COUNT(DISTINCT customer_id) AS unique_customers
    FROM sales
    GROUP BY sales_rep
    ORDER BY SUM(quantity * unit_price) DESC
"""

# 6. Year-over-year growth by region
QUERIES["Year-over-Year Growth by Region"] = """
    WITH yearly AS (
        SELECT region,
               substr(order_date, 1, 4) AS year,
               SUM(quantity * unit_price) AS revenue
        FROM sales
        GROUP BY region, year
    )
    SELECT c.region, c.year AS current_year,
           printf('$%,.2f', c.revenue) AS current_rev,
           printf('$%,.2f', p.revenue) AS prior_rev,
           printf('%.1f%%', (c.revenue - p.revenue) / p.revenue * 100) AS yoy_growth
    FROM yearly c
    JOIN yearly p ON c.region = p.region
                  AND CAST(c.year AS INTEGER) = CAST(p.year AS INTEGER) + 1
    ORDER BY c.region, c.year
"""

# 7. Customer segmentation by purchase frequency
QUERIES["Customer Segmentation by Purchase Frequency"] = """
    WITH freq AS (
        SELECT customer_id, COUNT(*) AS orders
        FROM sales GROUP BY customer_id
    )
    SELECT CASE
             WHEN orders = 1 THEN '1 - One-Time'
             WHEN orders BETWEEN 2 AND 3 THEN '2 - Occasional'
             WHEN orders BETWEEN 4 AND 6 THEN '3 - Regular'
             ELSE '4 - Loyal'
           END AS segment,
           COUNT(*) AS customers,
           printf('%.1f%%', COUNT(*) * 100.0 / (SELECT COUNT(*) FROM freq)) AS pct
    FROM freq
    GROUP BY segment
    ORDER BY segment
"""

# 8. Seasonal patterns (peak months)
QUERIES["Seasonal Patterns - Average Monthly Revenue"] = """
    SELECT CAST(substr(order_date, 6, 2) AS INTEGER) AS month_num,
           CASE CAST(substr(order_date, 6, 2) AS INTEGER)
               WHEN 1 THEN 'Jan' WHEN 2 THEN 'Feb' WHEN 3 THEN 'Mar'
               WHEN 4 THEN 'Apr' WHEN 5 THEN 'May' WHEN 6 THEN 'Jun'
               WHEN 7 THEN 'Jul' WHEN 8 THEN 'Aug' WHEN 9 THEN 'Sep'
               WHEN 10 THEN 'Oct' WHEN 11 THEN 'Nov' WHEN 12 THEN 'Dec'
           END AS month,
           printf('$%,.2f', AVG(quantity * unit_price)) AS avg_order_rev,
           COUNT(*) AS order_count
    FROM sales
    GROUP BY month_num
    ORDER BY month_num
"""

# 9. Average order value by product category
QUERIES["Average Order Value by Product Category"] = """
    SELECT product_cat AS category,
           printf('$%,.2f', AVG(quantity * unit_price)) AS avg_order_value,
           printf('$%,.2f', MIN(quantity * unit_price)) AS min_order,
           printf('$%,.2f', MAX(quantity * unit_price)) AS max_order,
           COUNT(*) AS orders
    FROM sales
    GROUP BY product_cat
    ORDER BY AVG(quantity * unit_price) DESC
"""

# 10. State-level revenue breakdown
QUERIES["Top 10 States by Revenue"] = """
    SELECT state, region,
           printf('$%,.2f', SUM(quantity * unit_price)) AS revenue,
           COUNT(*) AS orders
    FROM sales
    GROUP BY state
    ORDER BY SUM(quantity * unit_price) DESC
    LIMIT 10
"""

# 11. Product category mix by region
QUERIES["Product Category Mix by Region"] = """
    SELECT region, product_cat,
           printf('$%,.2f', SUM(quantity * unit_price)) AS revenue,
           printf('%.1f%%',
               SUM(quantity * unit_price) * 100.0 /
               (SELECT SUM(quantity * unit_price) FROM sales s2
                WHERE s2.region = sales.region)
           ) AS pct_of_region
    FROM sales
    GROUP BY region, product_cat
    ORDER BY region, SUM(quantity * unit_price) DESC
"""


def export_summary(conn, filepath):
    """Write a flat summary CSV that could feed into a dashboard."""
    query = """
        SELECT substr(order_date, 1, 7) AS month,
               region,
               product_cat,
               SUM(quantity)               AS total_qty,
               ROUND(SUM(quantity * unit_price), 2) AS total_revenue,
               COUNT(*)                    AS order_count,
               COUNT(DISTINCT customer_id) AS unique_customers
        FROM sales
        GROUP BY month, region, product_cat
        ORDER BY month, region, product_cat
    """
    rows = conn.execute(query).fetchall()
    headers = ["Month", "Region", "Category", "TotalQty",
               "TotalRevenue", "OrderCount", "UniqueCustomers"]
    with open(filepath, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)
    return len(rows)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    print("Multi-Region Sales Analytics Pipeline")
    print(f"Run date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # Connect and load data
    conn = sqlite3.connect(DB_PATH)
    create_table(conn)
    row_count = load_csv(conn, CSV_INPUT)
    print(f"Loaded {row_count} rows from {os.path.basename(CSV_INPUT)}")

    # Run each analytical query
    for title, sql in QUERIES.items():
        print_section(title)
        cur = conn.execute(sql)
        headers = [desc[0] for desc in cur.description]
        rows = cur.fetchall()
        print_rows(headers, rows)

    # Export summary report
    exported = export_summary(conn, REPORT_OUTPUT)
    print(f"\nExported {exported} summary rows to {REPORT_OUTPUT}")

    conn.close()
    print("\nDone.")


if __name__ == "__main__":
    main()

import csv
import sqlite3
from collections import Counter
from itertools import groupby
from statistics import mean
from pathlib import Path

# Sample data: one row per order; amounts are whole currency units.
DATA = [
    (1, 'Asha', 'Electronics', '2026-01-10', 'South', 'Chennai', 2, 600),
    (2, 'Ravi', 'Clothing', '2026-01-12', 'South', 'Madurai', 1, 500),
    (3, 'Asha', 'Clothing', '2026-02-01', 'South', 'Chennai', 3, 300),
    (4, 'Neha', 'Electronics', '2026-02-05', 'North', 'Delhi', 1, 2000),
    (5, 'Ravi', 'Grocery', '2026-02-08', 'South', 'Madurai', 4, 100),
    (6, 'Dev', 'Grocery', '2026-03-01', 'North', 'Delhi', 2, 250),
    (7, 'Neha', 'Clothing', '2026-03-03', 'North', 'Jaipur', 2, 750),
    (8, 'Dev', 'Electronics', '2026-03-04', 'North', 'Delhi', 1, None),
]
TOP_N = 3
LIMIT = 1000

class DataQualityError(Exception):
    pass

# Task 3: validate each row independently.
def clean(rows):
    for row in rows:
        try:
            if row[-1] is None:
                raise DataQualityError(f'Order {row[0]}: missing price')
            yield row
        except DataQualityError as error:
            print(error)


def amount(row):
    return row[6] * row[7]

# Task 1: six analytics functions.
def revenue(rows):
    return [(key, sum(amount(r) for r in group))
            for key, group in groupby(sorted(rows, key=lambda r: r[2]), key=lambda r: r[2])]


def top_customers(rows):
    totals = [(c, sum(amount(r) for r in rows if r[1] == c))
              for c in {r[1] for r in rows}]
    return sorted(totals, key=lambda x: (-x[1], x[0]))[:TOP_N]


def partition(rows):
    return sorted((r[0], 'High' if amount(r) >= LIMIT else 'Low') for r in rows)


def monthly(rows):
    return [(m, sum(amount(r) for r in rows if r[3][:7] == m))
            for m in sorted({r[3][:7] for r in rows})]


def repeat_customers(rows):
    return sorted((c, n) for c, n in Counter(r[1] for r in rows).items() if n > 1)


def average_basket(rows):
    return [(round(mean(amount(r) for r in rows), 2) if rows else None,)]

# Task 2: nested dictionary comprehension.
def region_city(rows):
    return {region: {city: sum(1 for r in rows if r[4] == region and r[5] == city)
                     for city in sorted({r[5] for r in rows if r[4] == region})}
            for region in sorted({r[4] for r in rows})}

# Task 4: SQL queries compatible with SQL Server and SQLite,
# except the top-N syntax, which is adapted for the local check.
QUERIES = {
    'Category revenue': 'SELECT category, SUM(qty*price) FROM sales WHERE price IS NOT NULL GROUP BY category ORDER BY category',
    'Top customers': f'SELECT TOP ({TOP_N}) customer, SUM(qty*price) AS total FROM sales WHERE price IS NOT NULL GROUP BY customer ORDER BY total DESC, customer',
    'Order partition': f"SELECT id, CASE WHEN qty*price >= {LIMIT} THEN 'High' ELSE 'Low' END FROM sales WHERE price IS NOT NULL ORDER BY id",
    'Monthly sales': 'SELECT SUBSTRING(order_date,1,7), SUM(qty*price) FROM sales WHERE price IS NOT NULL GROUP BY SUBSTRING(order_date,1,7) ORDER BY SUBSTRING(order_date,1,7)',
    'Repeat customers': 'SELECT customer, COUNT(*) FROM sales WHERE price IS NOT NULL GROUP BY customer HAVING COUNT(*) > 1 ORDER BY customer',
    'Average basket': 'SELECT ROUND(AVG(CAST(qty*price AS DECIMAL(18,2))),2) FROM sales WHERE price IS NOT NULL',
    'Region city counts': 'SELECT region, city, COUNT(*) FROM sales WHERE price IS NOT NULL GROUP BY region, city ORDER BY region, city',
}


def reconcile(connection, expected, local=False):
    results = []
    for name, query in QUERIES.items():
        if local and name == 'Top customers':
            query = query.replace(f'TOP ({TOP_N}) ', '') + f' LIMIT {TOP_N}'
        if local:
            query = query.replace('SUBSTRING(', 'SUBSTR(')
        actual = [tuple(row) for row in connection.cursor().execute(query).fetchall()]
        if name == 'Average basket':
            actual = [(round(float(row[0]), 2) if row[0] is not None else None,) for row in actual]
        python_rows = expected[name]
        status = 'MATCH' if python_rows == actual else 'DIFFERENCE: inspect data, filters and rounding'
        results.append((name, repr(python_rows), repr(actual), status,
                        'SQLite local check' if local else 'SQL Server'))
        print(name, ':', python_rows, '|', status)
    return results


def main():
    rows = list(clean(DATA))
    print(f'Valid orders: {len(rows)} / {len(DATA)}')
    grouped = region_city(rows)
    expected = dict(zip(QUERIES, [revenue(rows), top_customers(rows), partition(rows),
                    monthly(rows), repeat_customers(rows), average_basket(rows),
                    [(region, city, count) for region, cities in grouped.items()
                     for city, count in cities.items()]]))
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--sqlserver', help='pyodbc connection string for a database with the sample sales table')
    args = parser.parse_args()
    if args.sqlserver:
        import pyodbc
        connection = pyodbc.connect(args.sqlserver)
    else:
        connection = sqlite3.connect(':memory:')
        connection.execute('CREATE TABLE sales (id INT, customer VARCHAR(50), category VARCHAR(50), order_date VARCHAR(10), region VARCHAR(50), city VARCHAR(50), qty INT, price INT)')
        connection.executemany('INSERT INTO sales VALUES (?,?,?,?,?,?,?,?)', DATA)
    try:
        results = reconcile(connection, expected, local=not args.sqlserver)
    finally:
        connection.close()
    with (Path(__file__).parent / 'results.csv').open('w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        writer.writerow(['Metric', 'Python', 'SQL', 'Reconciliation', 'SQL engine'])
        writer.writerows(results)


if __name__ == '__main__':
    main()

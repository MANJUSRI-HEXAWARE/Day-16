# Sales Analytics – Reconciliation Note

## Results
Seven of eight sample orders are valid. Order 8 has a missing price and is reported using DataQualityError. Processing continues. All seven analytics comparisons match the equivalent SQL queries executed locally using SQLite. This is not a verified comparison with the Day 6 SQL Server report, which was not supplied.

## Rules used
Each sample row represents one order. Revenue is quantity × unit price. Top 3 customers are ranked by revenue, with customer name breaking ties. Orders worth 1000 or more are high value. Repeat customers have more than one valid order. Average basket is total valid revenue divided by valid order count (7000 / 7 = 1000). Missing-price orders are excluded from every metric on both sides.

## Task coverage
- Task 1: Six functions use comprehensions, generator expressions, groupby and Counter.
- Task 2: statistics.mean computes average basket; nested dictionary comprehensions count orders by region and city.
- Task 3: A plain loop raises and catches DataQualityError for missing prices.
- Task 4: Each Python result is compared with a separately executed SQL query. results.csv records both values, match status and SQL engine. No differences were observed on the sample. Differences on other data may result from filters, rounding, grouping rules or different input records; inspect both values before attributing a cause.
- Task 5: A plain loop is better when each record needs validation, exception handling, logging or multiple actions. A comprehension is clearer for simple filtering or transformation. The clean() function is an example where a loop is preferable.

## Run
Run `python sales.py` for the local demonstration (standard library only).

For SQL Server, install pyodbc (`pip install pyodbc`) and use a test database containing a sales table with columns id, customer, category, order_date (ISO date text), region, city, qty and price. Load the same DATA rows from sales.py into that table, including the NULL price. Then run `python sales.py --sqlserver "DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost;DATABASE=SalesDemo;Trusted_Connection=yes;"` (adjust server, database and driver). The SQL Server queries are included in sales.py. For actual Day 6 reconciliation, replace DATA and adapt the queries to the original schema and report rules. SQL Server execution has not been tested here.

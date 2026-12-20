# Server Log Analytics - Notes

## Task 1
The generator reads one line at a time using yield. Invalid lines are recorded and skipped, so processing continues.

## Task 2
Sorted errors are grouped by hour using groupby. chain flattens the hourly groups and islice selects the first ten errors in hour order.

## Task 3
A defaultdict(list) groups errors by service. A dictionary comprehension calculates average response time using all valid records, not just errors.

## Task 4
reduce compares response times pairwise. Built-in max gives the same result and is simpler. Both return None for empty input in this implementation.

## Task 5 - Comparison
Both approaches parse 100,000 identical generated log lines and select error response times. tracemalloc measures peak traced Python memory separately for each approach.

| Approach | Peak memory (bytes) | Readability |
|---|---:|---|
| Comprehension | 732225 | Short and clear for simple filtering |
| Explicit loop | 732081 | Easier to extend with additional logic |

Both return 33334 values and produce identical results. Both use O(k) output memory for k matching records; the generator avoids storing all input lines. Measured memory may vary by Python version and run. The hourly sorting in Task 2 does materialize errors in memory.

## Assumptions
The question does not specify a log format. The sample uses timestamp|level|service|response_ms. ERROR denotes an error; first ten errors are reported in sorted hour order, preserving input order within each hour. The 100,000-line benchmark is generated in memory lazily, so no extra file is needed.

from datetime import datetime
from itertools import groupby, chain, islice
from collections import defaultdict
from functools import reduce
from pathlib import Path
import tracemalloc

BASE = Path(__file__).resolve().parent

# Task 1: Read one line at a time and skip malformed records.
def read_logs(lines, invalid):
    for number, line in enumerate(lines, 1):
        try:
            stamp, level, service, response = line.strip().split('|')
            stamp = datetime.fromisoformat(stamp)
            response = int(response)
            if level not in ('INFO', 'WARN', 'ERROR') or not service or response < 0:
                raise ValueError('Invalid level, service or response time')
            yield stamp, level, service, response
        except ValueError as error:
            invalid.append((number, str(error)))


def measure(function):
    tracemalloc.start()
    try:
        result = function()
        _, peak = tracemalloc.get_traced_memory()
        return result, peak
    finally:
        tracemalloc.stop()


def main():
    invalid = []
    with (BASE / 'input.log').open() as file:
        records = list(read_logs(file, invalid))

    # Task 2: Combine error groups, sort by hour and count.
    errors = [r for r in records if r[1] == 'ERROR']
    hour = lambda r: r[0].replace(minute=0, second=0, microsecond=0)
    hourly = [(h, list(group)) for h, group in groupby(sorted(errors, key=hour), key=hour)]
    counts = {h: len(group) for h, group in hourly}
    first_ten = list(islice(chain.from_iterable(group for _, group in hourly), 10))

    # Task 3: Group errors and calculate averages across all valid records.
    service_errors = defaultdict(list)
    response_times = defaultdict(list)
    for record in records:
        response_times[record[2]].append(record[3])
        if record[1] == 'ERROR':
            service_errors[record[2]].append(record)
    averages = {s: sum(times) / len(times) for s, times in response_times.items()}

    # Task 4: Compare reduce and max, including empty input.
    times = [r[3] for r in records]
    reduced = reduce(lambda a, b: a if a >= b else b, times) if times else None
    maximum = max(times, default=None)
    assert reduced == maximum

    # Task 5: Both versions parse the same 100,000 generated log lines.
    def lines():
        for i in range(100000):
            level = 'ERROR' if i % 3 == 0 else 'INFO'
            yield f'2026-12-20 10:00:00|{level}|api|{i % 500}'

    def comprehension():
        return [r[3] for r in read_logs(lines(), []) if r[1] == 'ERROR']

    def explicit_loop():
        result = []
        for r in read_logs(lines(), []):
            if r[1] == 'ERROR':
                result.append(r[3])
        return result

    a, mem_a = measure(comprehension)
    b, mem_b = measure(explicit_loop)
    assert a == b
    output = ['SERVER LOG ANALYTICS', f'Valid records: {len(records)}',
              f'Malformed lines: {len(invalid)}', f'Errors: {len(errors)}',
              '\nMalformed line details:']
    output += [f'Line {n}: {e}' for n, e in invalid]
    output += ['\nErrors per hour:'] + [f'{h}: {n}' for h, n in counts.items()]
    output += ['\nFirst 10 errors (hour order):']
    output += [f'{t} | {level} | {s} | {ms} ms' for t, level, s, ms in first_ten]
    output += ['\nErrors by service:'] + [f'{s}: {len(rs)}' for s, rs in service_errors.items()]
    output += ['\nAverage response time per service:'] + [f'{s}: {ms:.2f} ms' for s, ms in averages.items()]
    output += [f'\nMaximum using reduce: {reduced}', f'Maximum using max: {maximum}',
               '\nMemory comparison (100,000 lines):', f'Matching errors: {len(a)}',
               f'Comprehension peak: {mem_a} bytes', f'Explicit loop peak: {mem_b} bytes',
               'Both results match: True']
    report = '\n'.join(output) + '\n'
    print(report, end='')
    notes = f'''# Server Log Analytics - Notes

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
| Comprehension | {mem_a} | Short and clear for simple filtering |
| Explicit loop | {mem_b} | Easier to extend with additional logic |

Both return {len(a)} values and produce identical results. Both use O(k) output memory for k matching records; the generator avoids storing all input lines. Measured memory may vary by Python version and run. The hourly sorting in Task 2 does materialize errors in memory.

## Assumptions
The question does not specify a log format. The sample uses timestamp|level|service|response_ms. ERROR denotes an error; first ten errors are reported in sorted hour order, preserving input order within each hour. The 100,000-line benchmark is generated in memory lazily, so no extra file is needed.
'''
    (BASE / 'notes.md').write_text(notes, encoding='utf-8')


if __name__ == '__main__':
    main()

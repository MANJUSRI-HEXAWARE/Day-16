import csv
from collections import Counter
from contextlib import contextmanager
from decimal import Decimal, InvalidOperation
from pathlib import Path

BASE = Path(__file__).resolve().parent
MODES = ('UPI', 'CARD', 'CASH', 'NET_BANKING')
FIELDS = ('payment_id', 'amount', 'mode')


NOTES = "# Payment File Ingestion – Notes\n\n## Task 1\nThe CSV contains 200 data rows, excluding the header. ValueError handles nonnumeric or nonpositive IDs; KeyError handles missing or blank required fields. InvalidAmountError handles malformed, nonfinite or nonpositive amounts. `raise InvalidAmountError(...) from error` preserves the original cause, which is recorded in the audit log.\n\n## Task 2\nThe custom `audit_file` context manager uses contextlib and try/finally to guarantee closure. The input and output files also use with statements. The audit section is written directly into notes.md.\n\n## Task 3\nException hierarchy:\n\n```text\nPaymentError\n├── ValidationError\n│   └── InvalidAmountError\n└── ReconciliationError\n```\n\nCatch subclasses before their parent classes. Duplicate successful payment IDs raise ReconciliationError. Unsupported modes raise ValidationError.\n\n## Task 4 – Anti-patterns\nThe supplied snippet is not visible in the question image, so these are representative examples of the two requested anti-patterns.\n\nBad: bare except catches even interruption and exit signals.\n```python\ntry:\n    payment = validate(row, seen)\nexcept:\n    print('Error')\n```\nBad: swallowing exceptions hides failures.\n```python\ntry:\n    payment = validate(row, seen)\nexcept ValueError:\n    pass\n```\nCorrected pattern (inside the processing loop):\n```python\ntry:\n    payment = validate(row, seen)\nexcept (PaymentError, ValueError, KeyError) as error:\n    report(line, error)\n```\nThe actual source uses separate ordered handlers, records the error type, message and original cause, and continues with the next record. Unexpected programming errors are not silently suppressed.\n\n## Task 5\nCounter counts rejected rows by exception type. A dictionary comprehension and generator expression calculate payment mode totals from valid records only. Decimal avoids binary floating-point rounding errors.\n\n## Sample assumptions\nNo CSV schema or validation rules were supplied beyond the screenshot. This example uses payment_id, amount and mode; IDs must be positive integers and unique among accepted records, amounts must be finite and positive, and modes are UPI, CARD, CASH and NET_BANKING. Blank required values are treated as missing keys. The sample contains 190 valid and 10 invalid rows. File-level I/O errors are not treated as row errors."


class PaymentError(Exception):
    pass


class ValidationError(PaymentError):
    pass


class InvalidAmountError(ValidationError):
    pass


class ReconciliationError(PaymentError):
    pass


# Task 2: close the audit log even if an exception occurs.
@contextmanager
def audit_file(path):
    log = open(path, 'w', encoding='utf-8')
    try:
        yield log
    finally:
        log.close()


# Tasks 1 and 3: validate a single payment.
def validate(row, seen):
    for field in FIELDS:
        if field not in row or row[field] is None or not row[field].strip():
            raise KeyError(field)

    payment_id = int(row['payment_id'])  # May raise ValueError
    if payment_id <= 0:
        raise ValueError('Payment ID must be positive')

    try:
        amount = Decimal(row['amount'])
        if not amount.is_finite() or amount <= 0:
            raise ValueError('Amount must be finite and positive')
    except (InvalidOperation, ValueError) as error:
        raise InvalidAmountError('Invalid amount: ' + row['amount']) from error

    mode = row['mode'].strip().upper()
    if mode not in MODES:
        raise ValidationError('Unsupported payment mode: ' + mode)
    if payment_id in seen:
        raise ReconciliationError('Duplicate payment ID: ' + str(payment_id))
    return {'payment_id': payment_id, 'amount': amount, 'mode': mode}


def process():
    valid, errors, seen = [], [], set()
    total = 0

    def report(line, error):
        name = type(error).__name__
        errors.append(name)
        message = f'Line {line}: {name}: {error}'
        if error.__cause__ is not None:
            message += f' | Cause: {type(error.__cause__).__name__}: {error.__cause__}'
        log.write(message + '\n')

    with audit_file(BASE / 'notes.md') as log:
        log.write(NOTES + "\n## Audit log\n\n```text\n")
        with open(BASE / 'input.csv', newline='', encoding='utf-8-sig') as source:
            for line, row in enumerate(csv.DictReader(source), start=2):
                total += 1
                # Task 4: catch specific errors and report them, never silently ignore.
                try:
                    payment = validate(row, seen)
                except InvalidAmountError as error:
                    report(line, error)
                except ValidationError as error:
                    report(line, error)
                except ReconciliationError as error:
                    report(line, error)
                except PaymentError as error:
                    report(line, error)
                except ValueError as error:
                    report(line, error)
                except KeyError as error:
                    report(line, error)
                else:
                    valid.append(payment)
                    seen.add(payment['payment_id'])

    # Task 5: Counter and dictionary/generator comprehensions.
    counts = Counter(errors)
    totals = {mode: sum((p['amount'] for p in valid if p['mode'] == mode), Decimal('0'))
              for mode in MODES}
    summary = ['ERROR SUMMARY REPORT', f'Total records: {total}',
               f'Successful: {len(valid)}', f'Failed: {len(errors)}',
               '', 'Failures by error type:']
    summary += [f'{name}: {count}' for name, count in sorted(counts.items())]
    summary += ['', 'Total amount by payment mode:']
    summary += [f'{mode}: {amount:.2f}' for mode, amount in totals.items()]
    summary += [f'Grand total: {sum(totals.values()):.2f}']
    with open(BASE / 'notes.md', 'a', encoding='utf-8') as report_file:
        report_file.write('```\n\n## Error summary\n\n```text\n' + '\n'.join(summary) + '\n```\n')
    output = '\n'.join(['PAYMENT FILE INGESTION', f'Total records: {total}',
                        f'Successful: {len(valid)}', f'Failed: {len(errors)}',
                        f'Audit log closed: {log.closed}',
                        'Processing completed. See notes.md for audit and summary.'])
    with open(BASE / 'output.txt', 'w', encoding='utf-8') as target:
        target.write(output + '\n\nAccepted payments:\n')
        writer = csv.DictWriter(target, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(valid)
    print(output)


if __name__ == '__main__':
    process()

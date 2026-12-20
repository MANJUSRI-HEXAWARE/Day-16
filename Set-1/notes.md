# Payment File Ingestion – Notes

## Task 1
The CSV contains 200 data rows, excluding the header. ValueError handles nonnumeric or nonpositive IDs; KeyError handles missing or blank required fields. InvalidAmountError handles malformed, nonfinite or nonpositive amounts. `raise InvalidAmountError(...) from error` preserves the original cause, which is recorded in the audit log.

## Task 2
The custom `audit_file` context manager uses contextlib and try/finally to guarantee closure. The input and output files also use with statements. The audit section is written directly into notes.md.

## Task 3
Exception hierarchy:

```text
PaymentError
├── ValidationError
│   └── InvalidAmountError
└── ReconciliationError
```

Catch subclasses before their parent classes. Duplicate successful payment IDs raise ReconciliationError. Unsupported modes raise ValidationError.

## Task 4 – Anti-patterns
The supplied snippet is not visible in the question image, so these are representative examples of the two requested anti-patterns.

Bad: bare except catches even interruption and exit signals.
```python
try:
    payment = validate(row, seen)
except:
    print('Error')
```
Bad: swallowing exceptions hides failures.
```python
try:
    payment = validate(row, seen)
except ValueError:
    pass
```
Corrected pattern (inside the processing loop):
```python
try:
    payment = validate(row, seen)
except (PaymentError, ValueError, KeyError) as error:
    report(line, error)
```
The actual source uses separate ordered handlers, records the error type, message and original cause, and continues with the next record. Unexpected programming errors are not silently suppressed.

## Task 5
Counter counts rejected rows by exception type. A dictionary comprehension and generator expression calculate payment mode totals from valid records only. Decimal avoids binary floating-point rounding errors.

## Sample assumptions
No CSV schema or validation rules were supplied beyond the screenshot. This example uses payment_id, amount and mode; IDs must be positive integers and unique among accepted records, amounts must be finite and positive, and modes are UPI, CARD, CASH and NET_BANKING. Blank required values are treated as missing keys. The sample contains 190 valid and 10 invalid rows. File-level I/O errors are not treated as row errors.
## Audit log

```text
Line 192: ValueError: invalid literal for int() with base 10: 'abc'
Line 193: ValueError: invalid literal for int() with base 10: 'abc'
Line 194: KeyError: 'amount'
Line 195: KeyError: 'amount'
Line 196: InvalidAmountError: Invalid amount: abc | Cause: InvalidOperation: [<class 'decimal.ConversionSyntax'>]
Line 197: InvalidAmountError: Invalid amount: -100 | Cause: ValueError: Amount must be finite and positive
Line 198: InvalidAmountError: Invalid amount: 0 | Cause: ValueError: Amount must be finite and positive
Line 199: ValidationError: Unsupported payment mode: OTHER
Line 200: ReconciliationError: Duplicate payment ID: 1
Line 201: ReconciliationError: Duplicate payment ID: 2
```

## Error summary

```text
ERROR SUMMARY REPORT
Total records: 200
Successful: 190
Failed: 10

Failures by error type:
InvalidAmountError: 3
KeyError: 2
ReconciliationError: 2
ValidationError: 1
ValueError: 2

Total amount by payment mode:
UPI: 16800.00
CARD: 14200.00
CASH: 16450.00
NET_BANKING: 14300.00
Grand total: 61750.00
```

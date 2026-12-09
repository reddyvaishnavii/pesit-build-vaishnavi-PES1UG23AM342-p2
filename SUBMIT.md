## How to run

After installing the dependencies listed in `requirements.txt` into a Python 3 environment, run this command from the repository root:

```bash
python app.py
```

Open http://127.0.0.1:5001/ in a browser.

## Assumptions I made

- The expected CSV is the source of truth for shipment IDs and rider assignments; each shipment has one assigned rider.
- Both files represent the same reconciliation period. Amounts are whole INR rupees; commas are thousands separators.
- Exact duplicate rows (same normalized rider, shipment, amount, mode and timestamp) count only once, but are flagged. Raw totals are shown alongside adjusted totals.
- Distinct transactions are summed, including negative adjustments. Multiple transactions and negative amounts are flagged for review, not automatically treated as fraud.
- Cash and UPI both count. Unrecognized modes are flagged. A zero expected amount requires no collection.
- Wrong-rider payments and unknown shipments remain in the recording rider's total; the expected amount stays with the assigned rider. Cross-rider activity is flagged on both sides.
- Difference is adjusted collected minus expected; a positive number is a surplus, a negative number is a shortage. A zero total does not guarantee all shipments match.

## One thing the AI got wrong and how I caught it

The AI's initial discrepancy preview omitted the assigned rider R3's cross-rider anomaly for SF3007, because R3's own payment of 799 matched the expected amount. Comparing the original collection rows showed R4 also recorded -200 for that shipment. The implementation now flags both sides of cross-rider activity, even when the assigned rider's amount balances, and includes a regression test. This was identified during AI-assisted verification; I should reproduce the test before submitting.

## One bug I hit and how I fixed it

During development, direct integer conversion of the collection amount column failed with a ValueError on the quoted CSV value `1,250`. The parser now validates whole-rupee number formats and removes thousands separators before conversion. A regression test checks `1,250` and `-200`. This failure was reproduced in the AI-assisted development environment; I should verify it locally before submitting.

## What I would do with more time

Add unique payment transaction IDs for reliable duplicate detection, configurable reconciliation periods, timestamp validation, downloadable exception reports, and an audit workflow for approving reversals and resolving wrong-rider transactions.

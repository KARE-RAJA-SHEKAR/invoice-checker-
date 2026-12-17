# Verification log
Run each file in `samples/` through the app and fill the **Actual** column honestly. If the AI got something wrong, write it down: that is the point.

| # | File | Messy because | Expected result | Actual result | What the tool got wrong / notes |
|---|------|---------------|-----------------|---------------|-------------------------------|
| 1 | 01_clean.pdf | clean control | ✅ Safe | | |
| 2 | 02_wrong_total.pdf | total 520, should be 480 | 🟡 Review (subtotal+tax mismatch) | | |
| 3 | 03_duplicate_of_01.pdf | same invoice, name/number formatted differently | 🛑 Duplicate (after approving #1) | | |
| 4 | 04_no_invoice_number.pdf | no invoice number or due date | 🟡 Review (missing field) | | |
| 5 | 05_messy_scan.jpg | rotated, blurred, noisy | 🟡/✅ depending on extraction | | |
| 6 | 06_high_value_ambiguous_date.pdf | £15,000; 03/04/2026 ambiguous | 🟡 Review (high value, date doubt) | | |

Order matters: **approve #1 first**, then upload #3.

## Logic-level checks (automated, `pytest`): 11 passed
Clean OK; wrong total; wrong line maths; missing number; future/old date; AI doubt; unreadable amount; duplicate despite `ACME Supplies Limited`/`inv42`; same file twice; re-bill with new number; different invoice same vendor stays OK.

## How I checked it
<!-- TODO: e.g. compared extracted values to the PDF by eye; tried 2 real invoices; changed prompt after X -->

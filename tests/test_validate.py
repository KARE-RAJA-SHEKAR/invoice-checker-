import os, sys, tempfile
from datetime import date
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ["LEDGER_DB"] = os.path.join(tempfile.mkdtemp(), "t.db")
import ledger  # noqa: E402
from validate import DUPLICATE, OK, REVIEW, validate  # noqa: E402

TODAY = date(2026, 12, 17)


def clean():
    return {"vendor_name": "Acme Supplies Ltd", "invoice_number": "INV-0042",
            "invoice_date": "2026-12-01", "due_date": "2026-12-31",
            "line_items": [{"description": "Paper", "quantity": 10, "unit_price": 5.0, "amount": 50.0},
                           {"description": "Pens", "quantity": 4, "unit_price": 2.5, "amount": 10.0}],
            "subtotal": 60.0, "tax": 12.0, "total": 72.0, "low_confidence_fields": []}


def test_clean_is_ok():
    assert validate(clean(), today=TODAY)[0] == OK


def test_total_mismatch():
    i = clean(); i["total"] = 78.0
    assert validate(i, today=TODAY)[0] == REVIEW


def test_line_math_wrong():
    i = clean(); i["line_items"][0]["amount"] = 55.0
    assert validate(i, today=TODAY)[0] == REVIEW


def test_missing_invoice_number():
    i = clean(); i["invoice_number"] = None
    assert validate(i, today=TODAY)[0] == REVIEW


def test_future_date_and_old_date():
    i = clean(); i["invoice_date"] = "2027-01-05"
    assert validate(i, today=TODAY)[0] == REVIEW
    i["invoice_date"] = "2025-01-05"
    assert validate(i, today=TODAY)[0] == REVIEW


def test_ai_doubt_forces_review():
    i = clean(); i["low_confidence_fields"] = ["invoice_date"]
    assert validate(i, today=TODAY)[0] == REVIEW


def test_unreadable_amount():
    i = clean(); i["total"] = "7z2"
    assert validate(i, today=TODAY)[0] == REVIEW


def test_duplicate_detected_despite_formatting():
    ledger.record(clean(), "hash1")
    dup = clean(); dup["vendor_name"] = "ACME Supplies Limited"; dup["invoice_number"] = "inv42"
    status, _ = validate(dup, ledger.find_matches(dup, "hash2"), today=TODAY)
    assert status == DUPLICATE


def test_same_file_twice():
    dup = clean(); dup["invoice_number"] = "ZZZ"
    assert validate(dup, ledger.find_matches(dup, "hash1"), today=TODAY)[0] == DUPLICATE


def test_rebill_new_number_goes_to_review():
    r = clean(); r["invoice_number"] = "INV-0099"
    assert validate(r, ledger.find_matches(r, "hash3"), today=TODAY)[0] == REVIEW


def test_different_invoice_same_vendor_ok():
    o = clean(); o["invoice_number"] = "INV-0050"; o["invoice_date"] = "2026-12-05"
    assert validate(o, ledger.find_matches(o, "hash4"), today=TODAY)[0] == OK

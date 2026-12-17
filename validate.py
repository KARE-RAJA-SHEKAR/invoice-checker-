"""Deterministic checks. The AI only extracts; this code decides what is safe.

Design rule: anything doubtful -> "needs review". A false alarm costs a clerk
30 seconds; a missed error costs a wrong payment.
"""
import os
import re
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

OK, REVIEW, DUPLICATE = "ok", "review", "duplicate"
TOLERANCE = Decimal("0.02")  # pennies of rounding allowed
HIGH_VALUE = Decimal(os.getenv("HIGH_VALUE_THRESHOLD", "10000"))
MAX_AGE_DAYS = 365
REQUIRED = {
    "vendor_name": "Vendor name",
    "invoice_number": "Invoice number",
    "invoice_date": "Invoice date",
    "total": "Total",
}


@dataclass
class Finding:
    level: str  # "block" (do not pay) or "review" (human must look)
    message: str


def to_dec(v):
    if v is None:
        return None
    if isinstance(v, Decimal):
        return v
    s = str(v).strip()
    if not s:
        return None
    s = re.sub(r"[£$€,\s]", "", s)
    try:
        return Decimal(s)
    except InvalidOperation:
        return None


def parse_date(s):
    if not s:
        return None
    s = str(s).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%d %b %Y", "%d %B %Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    return None


_SUFFIX = r"\b(ltd|limited|inc|llc|plc|co|company|corp|corporation|the)\b"


def norm_vendor(s):
    s = re.sub(r"[^a-z0-9 ]", " ", (s or "").lower())
    s = re.sub(_SUFFIX, " ", s)
    return " ".join(s.split())


def norm_invno(s):
    s = re.sub(r"[^A-Z0-9]", "", (s or "").upper())
    return re.sub(r"(?<=[A-Z])0+(?=\d)", "", s).lstrip("0")  # INV-0042 == inv42


def _blank(v):
    return v is None or str(v).strip() == ""


def validate(inv, matches=(), today=None):
    """inv: dict of extracted/edited fields. matches: ledger hits. Returns (status, findings)."""
    today = today or date.today()
    f = []

    # 1. Required fields
    for key, label in REQUIRED.items():
        if _blank(inv.get(key)):
            f.append(Finding("review", f"{label} is missing."))

    # 2. Amounts
    total = to_dec(inv.get("total"))
    subtotal = to_dec(inv.get("subtotal"))
    tax = to_dec(inv.get("tax"))
    for key in ("total", "subtotal", "tax"):
        if not _blank(inv.get(key)) and to_dec(inv.get(key)) is None:
            f.append(Finding("review", f"{key.title()} '{inv.get(key)}' is not a readable number."))

    lines = [l for l in (inv.get("line_items") or []) if any(not _blank(v) for v in l.values())]
    line_sum = Decimal(0)
    if not lines:
        f.append(Finding("review", "No line items were found."))
    for i, l in enumerate(lines, 1):
        q, p, a = to_dec(l.get("quantity")), to_dec(l.get("unit_price")), to_dec(l.get("amount"))
        if a is None:
            f.append(Finding("review", f"Line {i} has no readable amount."))
            continue
        line_sum += a
        if q is not None and p is not None and abs(q * p - a) > TOLERANCE:
            f.append(Finding("review", f"Line {i}: {q} x {p} = {q * p}, but amount is {a}."))

    if lines:
        if subtotal is not None and abs(line_sum - subtotal) > TOLERANCE:
            f.append(Finding("review", f"Line items add up to {line_sum}, but subtotal is {subtotal}."))
        base = subtotal if subtotal is not None else line_sum
        expected = base + (tax or Decimal(0))
        if total is not None and abs(expected - total) > TOLERANCE:
            hint = " (no tax found: is it missing?)" if tax is None else ""
            f.append(Finding("review", f"Subtotal + tax = {expected}, but total is {total}{hint}."))

    if total is not None:
        if total <= 0:
            f.append(Finding("review", "Total is zero or negative (credit note?)."))
        if total >= HIGH_VALUE:
            f.append(Finding("review", f"High-value invoice (>= {HIGH_VALUE}); needs a second look."))

    # 3. Dates
    idate, ddate = parse_date(inv.get("invoice_date")), parse_date(inv.get("due_date"))
    if not _blank(inv.get("invoice_date")) and idate is None:
        f.append(Finding("review", f"Invoice date '{inv.get('invoice_date')}' is not a readable date."))
    if idate:
        if idate > today:
            f.append(Finding("review", f"Invoice date {idate} is in the future."))
        elif (today - idate).days > MAX_AGE_DAYS:
            f.append(Finding("review", f"Invoice is over {MAX_AGE_DAYS} days old."))
    if not _blank(inv.get("due_date")) and ddate is None:
        f.append(Finding("review", f"Due date '{inv.get('due_date')}' is not a readable date."))
    if idate and ddate and ddate < idate:
        f.append(Finding("review", "Due date is before the invoice date."))

    # 4. The AI's own doubts
    for name in inv.get("low_confidence_fields") or []:
        f.append(Finding("review", f"The AI was unsure about: {name}. Check it against the original."))

    # 5. Duplicates (the original incident)
    for m in matches:
        r = m["row"]
        when = r["approved_at"][:10]
        if m["kind"] == "exact":
            f.append(Finding("block", f"Looks like a DUPLICATE of {r['vendor_raw']} #{r['invoice_number_raw']} "
                                      f"(total {r['total']}) already approved on {when}."))
        else:
            f.append(Finding("review", f"Same vendor, total and date as an invoice approved on {when} "
                                       f"(#{r['invoice_number_raw']}) but a different number. Possible re-bill."))

    if any(x.level == "block" for x in f):
        return DUPLICATE, f
    return (REVIEW if f else OK), f

"""Tiny SQLite record of approved invoices, used to catch double payments."""
import difflib
import os
import sqlite3
from datetime import datetime, timezone

from validate import norm_invno, norm_vendor, to_dec

DB = os.getenv("LEDGER_DB", "ledger.db")


def _conn():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.execute("""CREATE TABLE IF NOT EXISTS approved (
        id INTEGER PRIMARY KEY, file_hash TEXT, vendor_norm TEXT, invno_norm TEXT,
        invoice_date TEXT, total TEXT, vendor_raw TEXT, invoice_number_raw TEXT,
        approved_at TEXT)""")
    return c


def _same_vendor(a, b):
    return bool(a) and bool(b) and difflib.SequenceMatcher(None, a, b).ratio() >= 0.85


def find_matches(inv, file_hash):
    vn, no = norm_vendor(inv.get("vendor_name")), norm_invno(inv.get("invoice_number"))
    total, date_ = to_dec(inv.get("total")), (inv.get("invoice_date") or "").strip()
    out = []
    with _conn() as c:
        for r in c.execute("SELECT * FROM approved ORDER BY id DESC"):
            if r["file_hash"] == file_hash:
                out.append({"kind": "exact", "row": dict(r)})
            elif no and r["invno_norm"] == no and _same_vendor(vn, r["vendor_norm"]):
                out.append({"kind": "exact", "row": dict(r)})
            elif (_same_vendor(vn, r["vendor_norm"]) and total is not None
                  and to_dec(r["total"]) == total and r["invoice_date"] == date_):
                out.append({"kind": "similar", "row": dict(r)})
    return out


def record(inv, file_hash):
    with _conn() as c:
        c.execute(
            "INSERT INTO approved (file_hash, vendor_norm, invno_norm, invoice_date, total,"
            " vendor_raw, invoice_number_raw, approved_at) VALUES (?,?,?,?,?,?,?,?)",
            (file_hash, norm_vendor(inv.get("vendor_name")), norm_invno(inv.get("invoice_number")),
             (inv.get("invoice_date") or "").strip(), str(to_dec(inv.get("total"))),
             inv.get("vendor_name"), inv.get("invoice_number"),
             datetime.now(timezone.utc).isoformat()))

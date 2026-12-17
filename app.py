import hashlib

import pandas as pd
import streamlit as st

import ledger
from extract import extract_invoice
from validate import DUPLICATE, OK, REVIEW, validate

st.set_page_config(page_title="Invoice Checker", layout="wide")
st.title("Invoice Checker")
st.caption("The AI reads the invoice. Fixed checks (not the AI) decide if it is safe to approve.")

up = st.file_uploader("Upload a supplier invoice (PDF, PNG or JPG)", type=["pdf", "png", "jpg", "jpeg"])
if not up:
    st.info("Upload an invoice to begin.")
    st.stop()

data = up.getvalue()
fh = hashlib.sha256(data).hexdigest()
mime = up.type or "application/pdf"

if st.session_state.get(f"done_{fh}"):
    st.success("Approved and recorded. Upload another invoice.")
    st.stop()

if f"ext_{fh}" not in st.session_state:
    with st.spinner("Reading invoice..."):
        try:
            st.session_state[f"ext_{fh}"] = extract_invoice(data, mime)
        except Exception as e:  # noqa: BLE001
            st.error(f"Could not read this invoice automatically: {e}\n\nSend it for manual entry.")
            st.stop()
ext = st.session_state[f"ext_{fh}"]
doubt = set(ext.get("low_confidence_fields") or [])

left, right = st.columns([1, 1.2])
with left:
    st.subheader("Original")
    if mime.startswith("image"):
        st.image(data, use_container_width=True)
    elif hasattr(st, "pdf"):
        st.pdf(data, height=700)
    else:
        st.caption("PDF preview needs a newer Streamlit; open the file separately.")

with right:
    st.subheader("Extracted fields (edit anything that is wrong)")

    def field(label, key):
        v = ext.get(key)
        mark = " ⚠" if key in doubt else ""
        return st.text_input(label + mark, value="" if v is None else str(v), key=f"{key}_{fh}")

    c1, c2 = st.columns(2)
    with c1:
        vendor = field("Vendor", "vendor_name")
        inv_date = field("Invoice date (YYYY-MM-DD)", "invoice_date")
        po = field("PO number", "po_number")
    with c2:
        inv_no = field("Invoice number", "invoice_number")
        due = field("Due date (YYYY-MM-DD)", "due_date")
        cur = field("Currency", "currency")

    st.markdown("**Line items**")
    df = pd.DataFrame(ext.get("line_items") or [],
                      columns=["description", "quantity", "unit_price", "amount"])
    edited = st.data_editor(df, num_rows="dynamic", key=f"li_{fh}", use_container_width=True)
    lines = [{k: (None if pd.isna(v) else v) for k, v in row.items()}
             for row in edited.to_dict("records")]

    c3, c4, c5 = st.columns(3)
    with c3:
        subtotal = field("Subtotal", "subtotal")
    with c4:
        tax = field("Tax", "tax")
    with c5:
        total = field("Total", "total")

    inv = {"vendor_name": vendor, "invoice_number": inv_no, "invoice_date": inv_date,
           "due_date": due, "po_number": po, "currency": cur, "line_items": lines,
           "subtotal": subtotal, "tax": tax, "total": total,
           "low_confidence_fields": ext.get("low_confidence_fields") or []}

    status, findings = validate(inv, ledger.find_matches(inv, fh))

    if status == OK:
        st.success("✅ Safe to approve: all checks passed.")
    elif status == REVIEW:
        st.warning("🟡 Needs a human look before approving:")
    else:
        st.error("🛑 Do not pay: likely duplicate.")
    for x in findings:
        st.markdown(f"- {x.message}")

    if status == DUPLICATE:
        st.button("Approve", disabled=True)
        st.caption("Blocked. If this is genuinely a different invoice, ask a supervisor to review.")
    else:
        ok_to_go = True
        if status == REVIEW:
            ok_to_go = st.checkbox("I have checked the items above against the original invoice")
        if st.button("Approve and record", type="primary", disabled=not ok_to_go):
            ledger.record(inv, fh)
            st.session_state[f"done_{fh}"] = True
            st.rerun()

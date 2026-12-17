"""Generate synthetic test invoices into ./samples (dev only: needs reportlab + pillow)."""
import io, random
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from PIL import Image, ImageFilter, ImageDraw

def invoice_pdf(path, vendor, no, date, due, lines, subtotal, tax, total, note=""):
    c = canvas.Canvas(path, pagesize=A4); y = 800
    c.setFont("Helvetica-Bold", 16); c.drawString(50, y, vendor); y -= 30
    c.setFont("Helvetica", 11)
    if no: c.drawString(50, y, f"Invoice No: {no}"); y -= 16
    c.drawString(50, y, f"Date: {date}"); y -= 16
    if due: c.drawString(50, y, f"Due: {due}"); y -= 16
    c.drawString(50, y, "Bill to: Riverton City Council, Accounts Payable"); y -= 34
    c.drawString(50, y, "Description"); c.drawString(300, y, "Qty"); c.drawString(360, y, "Unit"); c.drawString(450, y, "Amount"); y -= 18
    for d, q, u, a in lines:
        c.drawString(50, y, d); c.drawString(300, y, str(q)); c.drawString(360, y, f"{u:.2f}"); c.drawString(450, y, f"{a:.2f}"); y -= 16
    y -= 14
    if subtotal is not None: c.drawString(360, y, f"Subtotal  {subtotal:.2f}"); y -= 16
    if tax is not None: c.drawString(360, y, f"VAT 20%  {tax:.2f}"); y -= 16
    c.setFont("Helvetica-Bold", 11); c.drawString(360, y, f"TOTAL  GBP {total:.2f}")
    if note: c.setFont("Helvetica", 9); c.drawString(50, 60, note)
    c.save()

L1 = [("Printer paper A4 (box)", 10, 5.00, 50.00), ("Whiteboard pens", 4, 2.50, 10.00)]
invoice_pdf("samples/01_clean.pdf", "Acme Supplies Ltd", "INV-0042", "01/12/2026", "31/12/2026", L1, 60, 12, 72)
invoice_pdf("samples/02_wrong_total.pdf", "Brightway Cleaning Ltd", "BW-7781", "02/12/2026", "01/01/2027",
            [("Office cleaning, Nov", 1, 400.00, 400.00)], 400, 80, 520)           # total should be 480
invoice_pdf("samples/03_duplicate_of_01.pdf", "ACME SUPPLIES LIMITED", "inv42", "01/12/2026", "31/12/2026", L1, 60, 12, 72,
            note="Reminder: payment overdue")                                      # same invoice, different look
invoice_pdf("samples/04_no_invoice_number.pdf", "Greenfield Landscaping", None, "03/12/2026", None,
            [("Grass cutting, Park Rd", 2, 150.00, 300.00)], 300, 60, 360)
invoice_pdf("samples/06_high_value_ambiguous_date.pdf", "Northern Roadworks plc", "NR-2026-118", "03/04/2026", "03/05/2026",
            [("Pothole repair, Ward 4", 1, 12500.00, 12500.00)], 12500, 2500, 15000)

# 05: messy "scan": rotated, noisy, blurred, low contrast
buf = io.BytesIO(); invoice_pdf(buf, "Kestrel IT Services", "KS-3310", "05/12/2026", "04/01/2027",
    [("Laptop dock", 3, 89.99, 269.97), ("HDMI cable", 5, 7.50, 37.50)], 307.47, 61.49, 368.96)
try:
    import fitz  # optional
    img = Image.open(io.BytesIO(fitz.open(stream=buf.getvalue()).load_page(0).get_pixmap(dpi=110).tobytes("png")))
except Exception:
    img = Image.new("RGB", (800, 1100), "white"); d = ImageDraw.Draw(img)
    d.text((40, 40), "Kestrel IT Services\nInvoice No: KS-3310\nDate: 05/12/2026\nLaptop dock 3 x 89.99 = 269.97\nHDMI cable 5 x 7.50 = 37.50\nSubtotal 307.47  VAT 61.49\nTOTAL GBP 368.96", fill="black")
img = img.convert("L").rotate(2.5, expand=True, fillcolor=235).filter(ImageFilter.GaussianBlur(1.1))
px = img.load(); random.seed(1)
for _ in range(img.width * img.height // 25):
    x, y = random.randrange(img.width), random.randrange(img.height); px[x, y] = max(0, px[x, y] - random.randint(20, 90))
img.convert("RGB").save("samples/05_messy_scan.jpg", quality=55)
print("samples written")

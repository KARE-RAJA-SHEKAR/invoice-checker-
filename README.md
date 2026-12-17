# The Invoice That Almost Got Paid: Kare Rajashekar

## The problem, in my words
A council's accounts team retypes hundreds of PDF/scanned invoices a week, and a typo (or a re-sent invoice) led to one being paid twice. They need a tool that reads an invoice and tells a clerk, quickly and honestly, **"safe to approve"** or **"look at this first"**. The real goal is not perfect extraction. It is *never silently wrong*: when unsure, the tool must say so.

## Questions I asked (and the answers), and questions I'd still ask
Asked on the challenge page: <!-- TODO: paste your question and the team's reply -->

Questions I would still ask the council:
1. Which payment/ERP system is used, and can we get an export or API to check duplicates against *real* paid history (not just what this tool has seen)?
2. Are invoices matched to purchase orders / goods-received? If so, PO number matching is the strongest check.
3. What approval thresholds and sign-off rules exist (e.g. who approves over £10k)?
4. Which invoice formats are common (top 10 suppliers)? Mostly typed PDFs or genuinely photographed scans?
5. Data protection: may invoices (bank details, personal data of sole traders) be sent to a third-party AI? Is UK/EU hosting required?
6. What is the cost of a false alarm vs a missed error, and what volume (hundreds/week) can one clerk review?
7. Do suppliers send credit notes, multi-page or multi-currency invoices?

## Assumptions I made
- UK council: dates are **day-first**, currency GBP, VAT-style tax line.
- One invoice per file; English; invoices are a few pages at most.
- **Conservative by design:** any doubt means "needs review". Only a fully clean invoice shows "safe".
- High-value threshold is £10,000 (env `HIGH_VALUE_THRESHOLD`); invoices older than 365 days or dated in the future need review.
- "Duplicate" = same file, or same vendor (fuzzy match) + same invoice number after normalising (`INV-0042` = `inv42`). Same vendor + total + date with a *different* number is flagged for review as a possible re-bill.
- A local SQLite file stands in for the council's real payment history.

## What I built and how to run it
A Streamlit web app. A clerk uploads a PDF/JPG/PNG and sees the original beside the extracted fields (vendor, invoice no., dates, PO, line items, subtotal, tax, total). Fields are editable. A banner shows:
- ✅ **Safe to approve**: all checks pass
- 🟡 **Needs a human look**: with the exact reasons listed (and the clerk must tick "I checked the original" to approve)
- 🛑 **Do not pay**: likely duplicate of an approved invoice (approve button disabled)

**Key design choice:** the AI (Gemini) *only extracts* (temperature 0, "never guess, use null", reports its own doubts). All safety decisions come from plain, testable Python in `validate.py`: line maths, subtotal + tax = total, date sanity, missing fields, duplicates, high value. An LLM is bad at being its own auditor, so it does not mark its own homework.

```bash
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # add free Gemini key from aistudio.google.com
streamlit run app.py
```
Deploy free: push to GitHub → share.streamlit.io → set `GEMINI_API_KEY` in Secrets.
Live link: <!-- TODO -->

## How I checked it works
- `pytest` (11 tests) covers the decision logic incl. duplicate detection despite formatting differences.
- 6 synthetic invoices (`make_samples.py`) run end-to-end, including a noisy rotated scan, a wrong-total invoice, a duplicate, a missing invoice number and an ambiguous date. Results, including what the tool got wrong, are in **VERIFICATION_LOG.md**.

## How I used AI tools
<!-- TODO: edit to be true for you. Draft: -->
- Used Claude to help plan the approach and draft the code/tests/README; I reviewed, ran and edited everything and I am responsible for it.
- The shipped product uses Gemini for extraction only.
- Things I checked myself rather than trusting AI: <!-- TODO e.g. ran tests, tried real invoices, changed X -->

## Known limits / what I'd do next
- The ledger is a local SQLite file: it resets on free hosting and only knows invoices approved *in this tool*. Next: check against the real payment system, plus PO / goods-received matching.
- Bank-detail change detection (classic invoice fraud) is not built; it would be my next check.
- No login/audit trail, one invoice per file, no handwriting guarantees, European number formats (1.234,56) unsupported.
- Sending invoices to an external AI needs the council's data-protection sign-off (question 5).
- Evaluate extraction accuracy on 50+ real invoices per supplier before trusting any "safe" label.

## Demo: <!-- TODO: link to a 3-5 minute video -->

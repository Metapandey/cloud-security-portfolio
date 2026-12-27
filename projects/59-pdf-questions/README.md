# 59 · Local PDF question answering

Find supporting sentences in text PDFs and cite page numbers. Use a trusted PDF or the supplied extracted page fixture. No document upload or hosted inference is involved.

[![Text pages and Local question feed Rank passages. Output and review paths show Page citations and No supporting text.](architecture.svg)](architecture.svg)

Run `python walkthrough.py 59` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Use trusted small text PDFs only. Scanned images require a separate OCR process.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py 59 --out report-59
python portfolio.py 59 --exception --out review-59
python portfolio.py 59 --input projects/59-pdf-questions/sample.json
```

Each new output directory contains `report.html` and `result.json`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

For a real local text PDF install the optional pinned dependency in a virtual environment with `python -m pip install -r projects/59-pdf-questions/requirements.txt`. Run `python pdf_question.py document.pdf "What is the retention period?"`. Only use trusted PDFs. A compressed stream may expand significantly. Encrypted, scanned and large PDFs are out of scope. The tool returns source passages, with no generative model.

| Field | Type | Example or record fields |
|---|---|---|
| `question` | Text | `How often are copies tested?` |
| `pages` | Array | Values |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
[
  {
    "page": 1,
    "passage": "Archive copies are tested every month."
  }
]
```

**Exception result** · `review` after changing `question` in the sample.

```json
[
  "No supporting passage"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_59`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.

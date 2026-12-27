# 59 · Local PDF question answering

Find supporting sentences in text PDFs and cite page numbers. Use a trusted PDF or the supplied extracted page fixture. No document upload or hosted inference is involved.

[![Text pages and Local question feed Rank passages. Output and review paths show Page citations and No supporting text.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 59` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Use trusted small text PDFs only. Scanned images require a separate OCR process.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py 59 --out report-59
python portfolio.py 59 --exception --out review-59
python portfolio.py 59 --input projects/59-pdf-questions/sample.json
```

Open `report.html` and `result.json` in each new directory. Output destinations must be new. Keep real data outside the checkout.

## Inputs and operation

For a real local text PDF install the optional pinned dependency in a virtual environment with `python -m pip install -r projects/59-pdf-questions/requirements.txt`. Run `python pdf_question.py document.pdf "What is the retention period?"`. Only use trusted PDFs. A compressed stream may expand significantly. Encrypted, scanned and large PDFs are out of scope. The tool returns source passages, with no generative model.

| Field | Type | Example or record fields |
|---|---|---|
| `question` | Text | `How often are copies tested?` |
| `pages` | Array | Values |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

The normal run should return `ready` and the following result.

```json
[
  {
    "page": 1,
    "passage": "Archive copies are tested every month."
  }
]
```

Change `question` as shown in the exception file. Expect `review` with these findings.

```json
[
  "No supporting passage"
]
```

Run `python -m unittest discover -s tests_local -k test_59` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.

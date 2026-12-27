# 58 · Static resume website

Build a standalone accessible resume from structured career data. Escape all content, exclude unsupported links and generate one offline HTML file.

[![Profile record and Website address feed Render escaped HTML. Output and review paths show Offline page and Invalid web link.](architecture.svg)](architecture.svg)

Run `python walkthrough.py 58` from the [repository root](../../README.md#run-the-local-portfolio). Blue marks inputs, green marks evidence and amber marks review.

**Before deployment** · Verify destination ownership separately. The renderer never visits a link.

## Run locally

Use Python 3.11+ from the repository root. The `--exception` case exits with code 1 for review.

```sh
python portfolio.py 58 --out report-58
python portfolio.py 58 --exception --out review-58
python portfolio.py 58 --input projects/58-static-resume/sample.json
```

Each new output directory contains `report.html` and `result.json`. Additional files for one or both runs include `index.html`. Use a fresh path for each run and keep real data outside the checkout.

## Inputs and operation

Open index.html from the output folder and print to PDF if desired. Only use public career details. The build does not modify the existing Cloudflare website.

| Field | Type | Example or record fields |
|---|---|---|
| `name` | Text | `Ayush Pandey` |
| `role` | Text | `Cloud Solutions Architect and Team Lead` |
| `website` | Text | `https://ayush-pandey-portfolio.pages.dev/` |
| `experience` | Array | team, work |

[Implementation](app.py) · [Sample](sample.json) · [Exception](exception.json) · [CSV and validation rules](../../docs/local-guide.md)

## Verify

**Sample result** · `ready`

```json
{
  "sections": 2
}
```

**Exception result** · `review` after changing `website` in the sample.

```json
[
  "Use a public HTTPS URL"
]
```

**Regression test** · `python -m unittest discover -s tests_local -k test_58`

Compare both reports after policy changes. The examples use synthetic data and do not deploy or assess live services.

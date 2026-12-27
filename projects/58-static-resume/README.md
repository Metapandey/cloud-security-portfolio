# 58 · Static resume website

Build a standalone accessible resume from structured career data. Escape all content, exclude unsupported links and generate one offline HTML file.

[![Profile record and Website address feed Render escaped HTML. Output and review paths show Offline page and Invalid web link.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 58` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Verify destination ownership separately. The renderer never visits a link.

## Run locally

From the repository root with Python 3.11 or newer, use the following commands. The second deliberately requests review and returns exit code 1.

```sh
python portfolio.py 58 --out report-58
python portfolio.py 58 --exception --out review-58
python portfolio.py 58 --input projects/58-static-resume/sample.json
```

Open `report.html` and `result.json` in each new directory. Additional files for one or both runs include `index.html`. Output destinations must be new. Keep real data outside the checkout.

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

The normal run should return `ready` and the following result.

```json
{
  "sections": 2
}
```

Change `website` as shown in the exception file. Expect `review` with these findings.

```json
[
  "Use a public HTTPS URL"
]
```

Run `python -m unittest discover -s tests_local -k test_58` for the project regression test. Compare both reports before using a changed policy. Local results use supplied records and synthetic fixtures. No live service has been provisioned or independently assessed.

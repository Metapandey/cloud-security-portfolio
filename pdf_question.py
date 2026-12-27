"""Read a local, trusted, text-only PDF. Install the optional dependency first."""

import json
import sys
from pathlib import Path

from portfolio import ensure, run


def answer(path, question):
    from pypdf import PdfReader

    ensure(path.stat().st_size <= 4_000_000, "PDF exceeds local limit")
    with path.open("rb") as stream:
        reader = PdfReader(stream, strict=True)
        ensure(
            not reader.is_encrypted and 0 < len(reader.pages) <= 50, "Unsupported PDF"
        )
        pages = []
        for page in reader.pages:
            content = " ".join(page.extract_text().split())
            pages.append(content or " ")
    docs = [p if p.strip() else "." for p in pages]
    ensure(
        any(p.strip() for p in pages) and sum(map(len, docs)) <= 1_000_000,
        "Text unavailable or too large",
    )
    return run("59", {"question": question, "pages": docs})[0]


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python pdf_question.py FILE QUESTION")
    try:
        record = answer(Path(sys.argv[1]), sys.argv[2])
    except Exception:  # noqa: BLE001 - avoid exposing parser errors or document text at CLI boundary
        print(
            "Unable to read PDF. Verify the optional dependency and use a trusted, small text PDF.",
            file=sys.stderr,
        )
        raise SystemExit(2)
    print(json.dumps(record, indent=2))
    raise SystemExit(int(bool(record["findings"])))

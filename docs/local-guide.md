# Offline project guide

## Start with a local run

Use Python 3.11 or newer from the repository root. On Windows use `py -3` instead of `python` if needed. The 52 paired examples use only the standard library. For the full atlas, first install PyYAML with `python -m pip install --require-hashes --only-binary=:all: -r requirements.txt`. The optional PDF file reader has its own pinned requirements. Project 59 uses synthetic text pages by default. Each project has its own implementation and fixtures. [Browse the directory](local-projects.md).

```sh
python portfolio.py --list
python portfolio.py B05
python portfolio.py B05 --exception
python portfolio.py B05 --out report-B05
python gallery.py
```

The B05 exception returns 1 because two ledger entries changed even though the total stayed the same. Open `report-B05/report.html` for the normal run and `.local-output/index.html` for the complete gallery. To run the gallery again, supply a fresh folder, for example `python gallery.py another-gallery`. The report viewer uses no scripts, analytics, backend or external assets.

## Bring an export

1. Copy the selected sample.json outside this repository. Replace the complete set of records, budgets, time units, scope and thresholds with authorized, sanitized values. Keep an unmodified copy of your source export.
2. Run `python portfolio.py F02 --input path/to/your.json --out path/to/new-report`. Output goes to standard output unless a new destination is specified. The parent must already exist. Never put sensitive output inside the repository or a shared or synced folder.
3. To replace arrays of records with CSV, specify one or more `--rows` options alongside an explicit configuration. Every array that is not replaced uses the values in the JSON file. Confirm the example rows have been removed from real configurations.

```sh
python portfolio.py F02 --input labs/F02-token-ledger/sample.json --rows usage=labs/F02-token-ledger/usage.csv
```

In this example the output is 2,600,000 microcents of actual spend. Projecting ten days to thirty gives 7.8 cents, rounded up to 8 cents at the budget boundary. A failed task still costs money.

Input contracts follow each project's example. Keep exact case and field names. Nested arrays of records use the shape of their first sample item. Top-level arrays used for records must be populated. Text fields are UTF-8. Numbers are nonnegative integers up to one trillion. CSV column names must match the record keys exactly. Text is literal. Numbers, arrays and booleans use JSON syntax such as `42`, `["a"]` and `true`. No formulas are executed. Each input file is limited to 2 MB, arrays to 2,500 entries and strings to 65,536 characters. Use small, reviewed batches and preserve window boundaries.

## Interpret a result

| Exit | Status | Action |
|---|---|---|
| 0 | ready | The supplied data passed this project's policy. Inspect the result before accepting it. |
| 1 | review | A finding requires review. Inspect the associated owner, evidence and exception example. |
| 2 | input or execution error | Check data shape, dependencies, filesystem access and destination. Stop any dependent process. |

A passing result is scoped to the project. For example, project 34 checks detections against labels, so a correctly detected alert can appear in a passing run. No score or framework mapping is a certification. Review the thresholds and obligations with the appropriate control owner.

## Cost and privacy boundaries

- The gallery runs on your own computer. It provisions nothing, uses no cloud credentials and makes no API calls. It does not require the earlier projects' Terraform stacks, remote state or cloud accounts. The existing cloud deployment workflows are separate and can create charges. Leave them off for this path.
- The MCP server uses local standard input and output, and trusts its administrator-supplied configuration. The optional service desk binds only to 127.0.0.1, with no authentication. Use it only for non-sensitive examples on a trusted computer and stop it with Ctrl+C. Never expose it publicly.
- AI examples use local retrieval, statistical rules or supplied model responses. They do not train a model or invoke a paid endpoint. The optional PDF reader needs pypdf. Docker and Terraform are optional for the service desk. Tool and image downloads require internet access. Only the optional service desk viewer and integration test open a loopback listener.
- Inputs, permissions, recovery attestations and approval fields are assumed to come from trusted upstream systems. Use synthetic data by default. The tools do not verify identities, issue credentials, change access, make financial decisions or enforce policy in external systems.
- Raw reports can contain supplied identifiers and authorized text. Keep the output and console logs private. Use an encrypted local workspace for approved data. Do not commit credentials, email exports, client files, unredacted prompts or cardholder data. Delete test output when no longer needed.
- For a controlled pilot, compare the local report against independently reviewed outcomes, record disagreements and replay after changes. Rollback is limited to discarding local output and restoring the previous reviewed configuration. Use separate approval and a tested rollback plan before applying a proposed change outside the tool.

## Tests

```sh
python -m unittest discover -s tests_local
python -m unittest discover -s labs
```

Every registered project has an expected result assertion, a negative case, invalid input checks and output checks. Integration coverage includes the MCP handshake, approval boundaries, local HTTP responses, archive contents, HTML escaping, CSV import, duplicate keys and ledger conservation. The CI workflow builds project 53's container, runs it without network access and tests its Terraform contract. This verifies the local edition only.

## Implementation references

- [MCP stdio transport](https://modelcontextprotocol.io/specification/2025-06-18/basic/transports) and [tool calls](https://modelcontextprotocol.io/specification/2025-06-18/server/tools)
- [Microsoft Foundry chat completion contract](https://learn.microsoft.com/en-us/azure/ai-foundry/openai/how-to/chatgpt)
- [Built-in Terraform data resource](https://developer.hashicorp.com/terraform/language/resources/terraform-data)
- [Python local HTTP server limitations](https://docs.python.org/3/library/http.server.html) and [PDF text extraction limitations](https://pypdf.readthedocs.io/en/stable/user/extract-text.html)

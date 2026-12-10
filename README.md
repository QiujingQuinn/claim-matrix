# Claim Matrix — Claim & Evidence Governance Toolkit

**Version:** 0.1.0 · **Author:** 秋鲸 Quinn · [中文](README.zh-CN.md)

[![Release v0.1.0](https://img.shields.io/badge/release-v0.1.0-blue)](https://github.com/QiujingQuinn/claim-matrix/releases/tag/v0.1.0) [![CI](https://github.com/QiujingQuinn/claim-matrix/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/QiujingQuinn/claim-matrix/actions/workflows/ci.yml) [![Code license](https://img.shields.io/badge/code-Apache--2.0-blue)](LICENSING.md)

**First release: 2026-12-10** · [Download release](https://github.com/QiujingQuinn/claim-matrix/releases/tag/v0.1.0) · [Quick start](START-HERE.md) · [Tagged source](https://github.com/QiujingQuinn/claim-matrix/tree/v0.1.0) · [Report a vulnerability privately](https://github.com/QiujingQuinn/claim-matrix/security/advisories/new)

An offline claim and evidence governance toolkit for researchers, developers and enterprise editors. Register scoped, versioned assertions and human-reviewed evidence mappings; run publication preflight, compare manually entered field values and identify registered downstream content. It does not verify evidence authenticity, read actual website text, determine legal compliance or prove GEO effects. All demo records are fictional. No third-party runtime package, network or paid API is required. Single-user IPv4 loopback UI; not a production security boundary. Do not expose it to a network or process sensitive data.

## Core workflow

Register claims and evidence → human review of mappings → publication preflight → save revisions and query registered dependencies. Import/export exchanges records; it does not collect pages or establish truth.

```mermaid
flowchart LR
  A[Claim registry] --> C[Reviewed evidence mapping]
  B[Evidence registry] --> C
  C --> D[Publication preflight]
  D --> E[Review or block]
  C --> F[Version snapshots and dependency queries]
```

## Install and start

Use a currently security-patched Python from the verified platform matrix below. Install the matching verified wheel in a virtual environment; download the [wheel](https://github.com/QiujingQuinn/claim-matrix/releases/download/v0.1.0/qiujing_claim_matrix-0.1.0-py3-none-any.whl) and [SHA256SUMS](https://github.com/QiujingQuinn/claim-matrix/releases/download/v0.1.0/SHA256SUMS) from the [release](https://github.com/QiujingQuinn/claim-matrix/releases/tag/v0.1.0). Verify the digest using [Quick start](START-HERE.md) before installation. Run the commands in the directory containing the wheel; no source checkout or `dist/` is required. No PyPI installation is claimed. For a source build, see [build instructions](docs/build.md). The required automated qualification matrix and the deferred compatibility targets are distinct.


### Platform qualification

| OS | Python 3.11 | Python 3.12 | Python 3.13 | Python 3.14 |
|---|---|---|---|---|
| Linux | Passed | Passed | Passed | Passed |
| Windows | Deferred | Deferred | Deferred | Passed |
| macOS | Deferred | Deferred | Deferred | Passed |

The table records the automated build/install/test results of [CI run 4](https://github.com/QiujingQuinn/claim-matrix/actions/runs/48489599622), not a certification of all installations or browser interactions. Six deferred jobs could not obtain a Python build meeting the security floor; software tests did not run in those jobs. The required CI matrix covers the six passing combinations; see [Actions](https://github.com/QiujingQuinn/claim-matrix/actions) for the actual status of the current commit. Deferred combinations remain unverified, not known incompatible. Qualification floors remain 3.11.18, 3.12.16, 3.13.18 and 3.14.11 respectively; use current security patches and recheck advisories.

```sh
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: . .venv/bin/activate
python -m pip install --no-index --no-deps qiujing_claim_matrix-0.1.0-py3-none-any.whl
claim-matrix --version
claim-matrix ui --workspace claim-matrix-workspace.sqlite3
```

Open `http://127.0.0.1:8765/` in your browser (use `--port 8766` if needed and change the URL). The first workspace is empty. Chinese and English UI share the same workspace and core API. Switch using the header link (page reload; save/export your draft first). Backend diagnostic strings, data keys and user data are not translated. The UI includes a fictional demo: load it and run preflight for four claims, three allowed and one blocked. Demo as-of date remains 2026-12-08. On 2026-12-10 the maintainer reported all five Windows browser checks passed on the final CI-qualified wheel (demo preflight, save/reload, language switching, XLSX round trip, rule blocking/history). This is not independent browser certification or verification on other platforms; HTTP tests are not browser tests.

## Workflow

1. Create a new draft, load the fictional demo, or import a Claim Matrix JSON/XLSX. Imports replace the draft, not saved history.
2. Use six form-based tables: claims, evidence, claim-evidence mappings, approved evidence sets, conflicts, publications. Record origin group, locator, access, validity, required qualifiers and owner. Extra qualifiers use typed name/value controls; lists use one entry per line. Apply each form and validate once references are complete. Links use exact claim version and evidence occurrence IDs.
3. Preflight the registry; for actual content manually enter the field values observed and check only the confirmed fields. Missing fields and mismatching values block release. No automatic text extraction or certification of manual input.
4. Supply a reason and commit a new snapshot. Reopening the same database restores its head. History snapshots can be exported. JSON/XLSX are internal full snapshots, CSV is single-table exchange or a report. A failed commit does not save the draft.
5. Committed claim semantic fields (subject, predicate, value, unit, qualifiers, required parts) and evidence identity fields (logical ID, version, origin group, locator, validity) cannot be rewritten under the same key within that workspace, even if the saved status was draft. Create a new version and review evidence anew. Status, disclosure, owner, review date, evidence availability and access can change in a new snapshot. Removing records from the current snapshot retains history and must respect references. Historical keys cannot be reused with changed content. Unsaved drafts remain editable. Optimistic revision checking prevents stale pages from overwriting newer commits.

The default database is `claim-matrix-workspace.sqlite3` in the current directory. Use `--workspace` to select another local file. Limit: 200 revisions and 4 MiB per canonical snapshot. Use separate directories/databases for different organizations. SHA-256 of the payload detects accidental corruption; it does not authenticate authors, timestamps or facts. Anyone with local file access may alter/copy/delete the database. No tamper-proof ledger, authentication, encryption, multi-user collaboration, trusted timestamp or granular access control. Back up the database after stopping the application. Commit or export unsaved changes before closing.

## Native Excel interchange

Use `examples/demo.xlsx` (fictional), `examples/blank.xlsx` (empty), or a generated workbook. Keep its seven sheet names, headers, single metadata row and dates. `meta` plus six data sheets; claims have separate market, channel, interval and value-type columns. Use `value_type` of `text / integer / number / boolean`. Dates must be YYYY-MM-DD text; preserve leading zeros in IDs as text. Composite fields (`extra_qualifiers`, `required_parts`, `covers`, `evidence_ids`, `single_value_predicates`) still use JSON objects/arrays, e.g. `{}`, `["unit"]`; the form UI avoids this syntax. Only the fixed `.xlsx` template is supported, not `.xls`, macros, formulas, external links or arbitrary complex spreadsheets. Strings are exported as text; formula cells are rejected. Limits: 4 MiB compressed, 16 MiB expanded, 5000 rows per table, 32767 characters per cell. HTTP JSON wrapping has additional limits; use CLI near size limits. Interoperability tested against an independent Python XLSX library, not certified on Microsoft Excel itself.

## CLI / SDK

```sh
claim-matrix init demo.json
claim-matrix validate demo.json
claim-matrix audit demo.json --at 2026-12-08 --output audit.json
claim-matrix audit demo.json --format csv --output audit.csv
claim-matrix gate demo.json CL-01 1 --market M1 --scope direct --at 2026-12-08 --fields entity predicate value unit market channel_scope interval
claim-matrix gate-values demo.json CL-01 1 --market M1 --scope direct --at 2026-12-08 --values examples/manual-values.json
claim-matrix impact demo.json CL-01 1
claim-matrix evidence-impact demo.json EV-04
claim-matrix export-table demo.json claims claims.csv
claim-matrix import-table demo.json claims updated.json claims.csv
claim-matrix export-xlsx demo.json matrix.xlsx
claim-matrix import-xlsx matrix.xlsx imported.json
claim-matrix workspace-save work.sqlite3 imported.json --expected 0 --reason "Initial import"
claim-matrix workspace-history work.sqlite3
claim-matrix workspace-load work.sqlite3 previous.json --revision 1
claim-matrix compare demo.json imported.json
```

`init --empty` creates an empty registry; set its `as_of` before use. `migrate examples/legacy.synthetic.json migrated.json` migrates the original synthetic research snapshot without inferring approvals or single-valued predicates. Exit 0 = success/no block; 1 = policy block or snapshot changes; 2 = invalid input/error. Demo audit returns 1 as expected; zero claims is not evidence of quality. `gate` is the legacy field-presence interface; `gate-values` compares manually declared actual values including type; `audit` assumes required fields are present. Day-granularity intervals are half-open. Conflict candidates are restricted to exact scope and current verified/approved/disclosable claims; no unit conversion, partial-scope intersection or semantic verification.

```python
from claim_matrix import Matrix, load
from claim_matrix.workspace import Workspace
from claim_matrix.xlsx import export_xlsx, import_xlsx
m = Matrix(load('demo.json'))
print(m.audit('2026-12-08'))
print(m.impact('CL-01', 1))
print(Workspace('work.sqlite3').get())
```

## Release qualification and research basis

[CI run 4](https://github.com/QiujingQuinn/claim-matrix/actions/runs/48489599622), fixed source commit `07869824438639e75db5d5c403f1f49295019a53`: all six environments passed 152 automated tests and 33 original synthetic assertions each, plus a separate security report job. Bandit reported three low-severity findings and no medium/high findings; pip-audit returned no advisory for the specified build dependency but does not negate the known build risk disclosed in [SECURITY.md](SECURITY.md). Report completion is not security certification. Research basis: [Enterprise GEO Engineering Practice (V)](https://github.com/QiujingQuinn/qiujing-research/blob/main/GEO/engineering-practice/05/brand-story-to-claim-matrix.en.md). Software licensing is separate from research copyright; synthetic tests do not prove business or GEO outcomes.

## Source, testing and licensing

After verified installation, run `python -m unittest discover -s tests -v` and `python baseline/validate_claim_matrix.py`. Optional `tests/browser_smoke.py` requires Playwright/Chromium; `tests/comparator_optional.py` uses jsonschema and openpyxl, which are not runtime dependencies. See [data contract](docs/data-contract.md). A fixed-version Open Knowledge 0.13.0 comparison was executed against a5; differences in task semantics prevent an overall ranking. The package does not check original evidence-file hashes or automate semantic fact checking. Remote CI results and unverified targets are documented in Platform qualification above. License scope: Apache-2.0 code, CC0-1.0 synthetic examples, CC BY 4.0 documentation, see [LICENSING.md](LICENSING.md). All bundled examples are fictional.

## Input limits
Unknown required-part names and malformed manual values are rejected. XLSX import limits XML depth to 64, nodes to 300,000 per parsed part, and cell text to 32,767 characters. Export validates generated parts and preserves carriage returns. The schema version remains 1; previously accepted malformed snapshots may require manual correction. No automatic migration or semantic truth check.

<p align="center"><img src="docs/images/cover.svg" alt="SchemaHarbor — model-driven data platform" width="100%"></p>

# SchemaHarbor

**One typed schema, several interfaces.** SchemaHarbor is an original, local-first educational document platform with a Python model registry, transactional SQLite persistence, HTTP administration, scoped AI tools, model-aware analytics, and a native C++20 retrieval component.

It is inspired by the model-driven application-data category illustrated by [Beanie](https://github.com/BeaniePlatform/beanie), not a fork, clone, or replacement. Beanie's source was not reused. This project was developed with AI assistance as a portfolio learning project.

## Local console

![SchemaHarbor dashboard with synthetic tickets and C++ retrieval](docs/images/dashboard.png)

*Actual screenshot captured by the passing Chromium integration in [GitHub Actions](https://github.com/abanob219/SchemaHarbor/actions/runs/52879108401), using 1,000 synthetic tickets.*

### Interactive browser playground

Open [the playground HTML](docs/index.html) locally in a browser (download the file if you're viewing it on GitHub). Create and edit synthetic records, filter and search, explore grouped totals, and soft-delete or restore records. This is a self-contained JavaScript illustration: no backend, C++ engine, SQLite, authentication, or MCP. To try those real features, install the actual app below. The playground does not persist data and sends no records to a server.

## What you can do

| Layer | Implemented |
|---|---|
| Model registry | Pydantic validation, public/write-only classification, typed metadata |
| Storage | SQLite WAL, transactional CRUD, soft delete/restore, optimistic revision checks |
| Access | Explicit tenant-bound reader/editor principals, scoped SQL operations |
| Analytics | Allowlisted grouping, numeric sum/mean, filtered aggregates |
| Retrieval | Hashed TF-IDF, cosine similarity, exact bounded top-k in C++20 |
| HTTP | FastAPI typed endpoints, OpenAPI, safe public projections, interactive local console |
| MCP | Four read-only stdio tools: schema, listing, retrieval, grouped metrics |
| Observability | Append-only application audit events containing field names, not values |

![Architecture](docs/images/architecture.svg)

## Quickstart

Python 3.11+ is required; SQLite is built into Python. A compiler is **optional**. No external database, cloud subscription, or API key is needed. The Python wheel does not bundle a native C++ binary and is not published to PyPI.

### Option A — install the Python package, no compiler (macOS/Linux)

```bash
git clone https://github.com/abanob219/SchemaHarbor.git
cd SchemaHarbor
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
schemaharbor --version
schemaharbor demo --python-only --db harbor-demo.db --rows 1000
```

On Windows PowerShell, activate the environment with `.venv\Scripts\Activate.ps1` instead. Python-only use requires no POSIX make tooling. If you downloaded a release wheel, install it with `python -m pip install ./schemaharbor-0.1.1-py3-none-any.whl` instead of installing the source tree.

### Option B — build the optional C++20 ranker

From a cloned source checkout with the same virtual environment activated and a C++20 compiler:

```bash
python -m pip install ".[test]"
make all
make test
schemaharbor demo --ranker build/rank --db harbor-demo.db --rows 1000
```

The CLI prints the selected retrieval engine. An absent default ranker uses the Python reference; an explicitly specified missing ranker is rejected. Use `--python-only` to disable automatic native discovery.

Open **http://127.0.0.1:8795**. Paste the randomly generated local demo key printed by the CLI. Explore the tickets and assets collections, select dimensions and measures, try the search `gateway timeout`, and inspect the audit timeline. Open **/docs** for the full CRUD API.

The demo inserts synthetic tickets and assets into a local database on the first run. No real customer data is included. The display console does not provide a write form; create, patch, soft-delete and restore through the authenticated API. The default serve address is loopback only.

### API example

Use the key from the terminal, not a hardcoded credential. The example email is fictional.

```bash
read -rs HARBOR_KEY
curl -s http://127.0.0.1:8795/api/models -H "Authorization: Bearer $HARBOR_KEY"
curl -s -X POST http://127.0.0.1:8795/api/tickets/documents \
  -H "Authorization: Bearer $HARBOR_KEY" -H 'Content-Type: application/json' \
  -d '{"title":"Gateway timeout","customer_email":"demo@example.invalid","hours":2.0}'
unset HARBOR_KEY
```

The response contains the public document and revision, but not the email or confidential note. PATCH requests require the expected revision; competing writes receive HTTP 409. Application audit events never include private field values. See [API guide](docs/API.md).

## Benchmark and correctness

The included reproducible synthetic benchmark uses 2,000 tickets and 400 assets. The C++ implementation and Python reference returned the same top 10 IDs, with negligible floating-point score difference. It is important that **the subprocess-based C++ ranker is slower end-to-end here**; Python-to-process serialization and startup dominate this workload. The experiment measures integration overhead rather than claiming a native speedup.

![Benchmark chart](docs/images/benchmark.png)

[Raw measurements](docs/benchmark.json) | Reproduce: `PYTHONPATH=. python scripts/benchmark.py 2000`

### Retrieval quality: an established baseline

A second reproducible exercise compares the current scanned hashed TF-IDF component against SQLite FTS5 BM25 on the same 700 synthetic ticket documents. Fourteen direct lexical queries and seven deliberately harder paraphrases are scored against their preassigned maintenance category. Both engines score 1.0 precision@5 on the direct probe. The paraphrase probe is much harder: hashed TF-IDF reaches 0.143 precision@5 (MRR@5 0.350); FTS5 reaches 0.286 (MRR@5 0.286). This illustrates lexical mismatch and feature-hash collisions, not semantic understanding.

FTS5 builds an in-memory lexical index before queries, while the current Python engine recomputes vectors on each search. FTS5 is faster here; these are different retrieval architectures, not a language speed comparison. The template corpus is synthetic, repetitive and deliberately small, so this is not evidence of generalization or production performance. FTS5 is a benchmark baseline, not a new production feature.

[Raw quality/latency measurements and individual cases](docs/retrieval-quality.json) | Reproduce: `PYTHONPATH=. python scripts/retrieval_quality.py --out docs/retrieval-quality.json` (requires SQLite FTS5).

## Test coverage

`make test` covers strict model validation, public-field redaction, authentication, tenant scope, concurrent revision conflicts, soft-delete/restore, filtered aggregates, audit redaction, native/Python agreement, HTTP integration, and read-only MCP tool registration.

A browser integration and screenshot script is provided at `scripts/screenshot.py`. It is intended for a developer machine with Playwright Chromium installed:

```bash
python -m pip install playwright
python -m playwright install chromium
PYTHONPATH=. python scripts/screenshot.py
```

The original v0.1.0 HTTP and native tests passed locally, and both unit and Chromium browser jobs passed on GitHub Actions. The browser test verified model switching, live aggregates, C++ search and pagination; the captured dashboard is shown above. The CI workflow also checks the separately installed Python wheel and contains a browser regression for the standalone playground. To run the playground test with Chromium installed: `python scripts/playground_smoke.py`.

## Design notes

- [Architecture and threat boundary](docs/DESIGN.md)
- [HTTP and MCP usage](docs/API.md)
- [Interview walkthrough](docs/INTERVIEW.md)

**Scope:** local development and learning; not a production replacement for MongoDB or Beanie. No encryption-at-rest implementation, OAuth, rate-limiting gateway, HA, multi-node replication, notebook sandbox, or real-world production deployment. SQLite stores private fields as plaintext: use synthetic data, restrict the DB file, and do not deploy this prototype for sensitive workloads. Audit is append-only through application code, not tamper-proof at the storage layer. Feature hashing can collide; retrieval is lexical similarity rather than an embedding or LLM. 

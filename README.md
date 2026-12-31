<p align="center"><img src="docs/images/cover.svg" alt="SchemaHarbor — model-driven data platform" width="100%"></p>

# SchemaHarbor

**One typed schema, several interfaces.** SchemaHarbor is an original, local-first educational document platform with a Python model registry, transactional SQLite persistence, HTTP administration, scoped AI tools, model-aware analytics, and a native C++20 retrieval component.

It is inspired by the model-driven application-data category illustrated by [Beanie](https://github.com/BeaniePlatform/beanie), not a fork, clone, or replacement. Beanie's source was not reused. This project was developed with AI assistance as a portfolio learning project.

## Live console

![SchemaHarbor dashboard with synthetic tickets and C++ retrieval](docs/images/dashboard.png)

*Actual screenshot captured by the passing Chromium integration in [GitHub Actions](https://github.com/abanob219/SchemaHarbor/actions/runs/52879108401), using 1,000 synthetic tickets.*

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

## Quickstart (macOS/Linux)

Python 3.11+ and a C++20 compiler are required for the native engine. SQLite is built into Python. No external database, cloud subscription, or API key is needed.

```bash
git clone https://github.com/abanob219/SchemaHarbor.git
cd SchemaHarbor
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
make all
make test
python -m schemaharbor demo --rows 1000
```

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

## Test coverage

`make test` covers strict model validation, public-field redaction, authentication, tenant scope, concurrent revision conflicts, soft-delete/restore, filtered aggregates, audit redaction, native/Python agreement, HTTP integration, and read-only MCP tool registration.

A browser integration and screenshot script is provided at `scripts/screenshot.py`. It is intended for a developer machine with Playwright Chromium installed:

```bash
python -m pip install playwright
python -m playwright install chromium
PYTHONPATH=. python scripts/screenshot.py
```

The HTTP and native tests passed locally, and both unit and Chromium browser jobs passed on GitHub Actions. The browser test verified model switching, live aggregates, C++ search and pagination; the captured dashboard is shown above.

## Design notes

- [Architecture and threat boundary](docs/DESIGN.md)
- [HTTP and MCP usage](docs/API.md)
- [Interview walkthrough](docs/INTERVIEW.md)

**Scope:** local development and learning; not a production replacement for MongoDB or Beanie. No encryption-at-rest implementation, OAuth, rate-limiting gateway, HA, multi-node replication, notebook sandbox, or real-world production deployment. SQLite stores private fields as plaintext: use synthetic data, restrict the DB file, and do not deploy this prototype for sensitive workloads. Audit is append-only through application code, not tamper-proof at the storage layer. Feature hashing can collide; retrieval is lexical similarity rather than an embedding or LLM. 

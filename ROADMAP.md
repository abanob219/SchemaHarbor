# SchemaHarbor roadmap

This is an early-stage local prototype, not a promise of production support. Items below are candidates for contributor discussion.

## v0.1.0: released baseline

- [x] Typed model registry and SQLite storage
- [x] Transactional updates, revision conflicts, soft deletion and restoration
- [x] Tenant-scoped access and public field projections
- [x] FastAPI console and model-driven analytics
- [x] C++20 bounded top-k, Python reference and read-only MCP
- [x] Unit, browser and benchmark checks

## Small contributions

- [ ] Add a third validated example model and a short guide to registering it.
- [ ] Add a downloadable aggregate CSV export to the local console, preserving public fields and current scope.
- [ ] Add empty-state UI tests for an empty collection and an unmatched search.
- [ ] Improve setup docs for Windows with a supported C++ compiler.

## Larger engineering questions

- [ ] Evaluate a persistent native worker or binary ranking protocol against the existing reference; measure process overhead separately.
- [ ] Explore SQLite FTS5 as a lexical retrieval baseline, with a recall and latency comparison.
- [ ] Explore model migration and schema-version reconciliation.
- [ ] Review requirements for production deployment; authentication, encryption, resource limits, and operational security need separate engineering work.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the development and testing workflow. Please do not use real user data in the project demo.

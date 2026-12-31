# Architecture and trade-offs

## Invariants
1. Every document belongs to a tenant and registered collection. The access layer resolves tenant from the configured credential, not user-provided query parameters.
2. Public projection is central: list/get/search/aggregate/audit never expose private field values. Private values remain in the SQLite file.
3. Mutations use a single transaction with a revision precondition and matching audit event. Two callers racing on the same version cannot both succeed.
4. A deleted record remains stored but is hidden from ordinary reads and analytics until authorized restoration.
5. Only model-defined categories and measures are filterable; all data values and JSON paths are passed as bound parameters. MCP has no write or free-form SQL tool.
6. Search bounds candidate count, feature dimension and result count; native subprocess input and output are finite and validated.

## Algorithm
Tokenize public text, hash the tokens to 128 dimensions using a deterministic hash, compute log-scaled term frequency and document-fitted inverse document frequency, and score vectors by cosine. C++ maintains a min-oriented heap of size k with deterministic tie-breaking; ranking work is O(Nd + N log k), heap memory O(k) plus vectors. Python produces a full sorted reference. The subprocess boundary adds serialization costs; a binary protocol or in-process extension would be a follow-up optimization.

## Datastore
SQLite WAL lets concurrent readers observe committed snapshots while the write path serializes mutations with BEGIN IMMEDIATE. Keyset pagination avoids offset regressions; it does not promise a fixed snapshot across multiple independent requests. Analytical grouping is delegated to SQLite JSON functions. The Python app accepts one bounded JSON document at a time; it is not a replacement for a database server.

## Boundary and limitations
The local server accepts explicit configured keys. Do not expose directly to the internet. Key rotation, TLS, per-field write policies, external identity federation, audited operator access and cryptographic encryption-at-rest are not implemented. APIS and MCP use the same public projection; local database owners can still read plaintext and alter audit history. Bearer keys are high entropy and stored as SHA-256 digests inside the authenticator. The app does not accept secrets in source or URL. This design is a teaching prototype and not a production security certification.

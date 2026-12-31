# Interfaces

## HTTP

All data endpoints require a configured `Authorization: Bearer ...` header.
The tenant and role are associated with the key. Reader roles can query; editors can mutate.

- GET /api/models — registered public model metadata
- GET /api/{collection}/documents — public active document list; parameters where (JSON), limit, after
- POST /api/{collection}/documents — validate and create; returns revision 1
- GET /api/{collection}/documents/{id} — public fields
- PATCH /api/{collection}/documents/{id} — JSON with revision and changes
- DELETE /api/{collection}/documents/{id}?revision=1 — soft delete
- POST /api/{collection}/documents/{id}/restore?revision=2 — restore
- GET /api/{collection}/analytics?group=priority&measure=hours
- GET /api/{collection}/search?q=network&k=5
- GET /api/audit — latest tenant event metadata
- GET /health — process health only, no data
- GET /docs — FastAPI OpenAPI

For a non-demo session, set HARBOR_PRINCIPALS to a JSON array of entries with key, tenant, subject and role (reader or editor). Generate keys using Python's secrets.token_urlsafe(32). Keep configuration out of version control. Run `python -m schemaharbor serve --db harbor.db`.

## MCP (stdio)

Set HARBOR_DB, HARBOR_PRINCIPALS and HARBOR_MCP_KEY using a credential configured with reader role scoped to one tenant. Optionally set HARBOR_RANKER to the absolute path of build/rank. Start `python -m schemaharbor.mcp_server` using your local MCP host. Standard output is reserved for protocol messages. Four read-only operations are exposed: list_models, list_documents, search_documents, group_metrics. No external model, tool execution, arbitrary SQL, or write operation is provided. External host setup is not claimed tested.

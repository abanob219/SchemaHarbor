# Interview walkthrough

1. Run the tests and demo yourself. Explain what you implemented, reviewed, modified or learned; acknowledge AI assistance accurately.
2. Define a new model with public/private fields. Register its grouping, measures and searchable text; note that the interfaces share the registry.
3. Show how a stale revision receives 409 and why transactions include audit events. Try the same document ID using a different local tenant key; observe a 404.
4. Explain why hashed TF-IDF is not a neural embedding, how collisions degrade ranking, and why a heap avoids sorting all candidates.
5. Discuss the benchmark: native and reference agree, but the text subprocess overhead makes native slower. Propose a binary protocol or extension and test it, rather than invent a speedup.
6. Explain what would need production work: OAuth, encryption, operational limits, migrations, proper isolation tests, storage access control, disaster recovery and security review.

A truthful project description: "AI-assisted local document-platform prototype; typed Python models, transactional SQLite, FastAPI, C++ cosine top-k ranking, read-only MCP. Reproduced tests and benchmark." Do not claim production deployment or commercial scale.

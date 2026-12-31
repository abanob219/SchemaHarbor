"""Command-line interface for the local-only SchemaHarbor server."""
import argparse
import secrets
import os
from pathlib import Path

import uvicorn

from . import __version__
from .store import Store
from .access import Access
from .api import build_app
from .demo import seed


def main():
    ap = argparse.ArgumentParser(description="SchemaHarbor local platform")
    ap.add_argument("--version", action="version", version=f"SchemaHarbor {__version__}")
    ap.add_argument("command", choices=["seed", "serve", "demo"])
    ap.add_argument("--db", default="harbor.db", help="Local SQLite file")
    ap.add_argument("--rows", type=int, default=1000, help="Synthetic tickets (1–5000)")
    ap.add_argument("--port", type=int, default=8795, help="Loopback HTTP port")
    engine = ap.add_mutually_exclusive_group()
    engine.add_argument("--ranker", type=Path, help="Path to built C++ ranker")
    engine.add_argument("--python-only", action="store_true", help="Disable optional native ranker")
    args = ap.parse_args()
    if not 1 <= args.rows <= 5000:
        ap.error("--rows must be 1–5000")
    if not 1 <= args.port <= 65535:
        ap.error("--port must be 1–65535")
    ranker = None if args.python_only else (args.ranker or Path("build/rank")).resolve()
    if args.ranker and (not ranker.is_file() or not os.access(ranker, os.X_OK)):
        ap.error("--ranker must point to a built executable")
    if ranker and (not ranker.is_file() or not os.access(ranker, os.X_OK)):
        ranker = None
    store = Store(args.db)
    if args.command in ("seed", "demo"):
        print("Seeded synthetic dataset" if seed(store, args.rows) else "Database already populated")
    if args.command == "seed":
        return
    if args.command == "demo":
        token = secrets.token_urlsafe(32)
        access = Access([dict(key=token, tenant="demo", subject="local-demo", role="editor")])
        print("LOCAL demo key (paste into dashboard):", token, flush=True)
    else:
        access = Access.from_env()
    print("Retrieval engine:", "C++ subprocess" if ranker else "Python", flush=True)
    uvicorn.run(build_app(store, access, ranker), host="127.0.0.1", port=args.port)


if __name__ == "__main__":
    main()

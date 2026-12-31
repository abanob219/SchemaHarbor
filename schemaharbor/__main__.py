import argparse,os,secrets,json,sys
from pathlib import Path
import uvicorn
from .store import Store
from .access import Access
from .api import build_app
from .demo import seed
def main():
    ap=argparse.ArgumentParser(description="SchemaHarbor local platform")
    ap.add_argument("command",choices=["seed","serve","demo"])
    ap.add_argument("--db",default="harbor.db")
    ap.add_argument("--rows",type=int,default=1000)
    ap.add_argument("--port",type=int,default=8795)
    ap.add_argument("--ranker",default=str(Path("build/rank").resolve()))
    args=ap.parse_args(); store=Store(args.db)
    if args.command in ("seed","demo"):
        print("Seeded synthetic dataset" if seed(store,args.rows) else "Database already populated")
    if args.command=="seed": return
    if args.command=="demo":
        token=secrets.token_urlsafe(32)
        access=Access([dict(key=token,tenant="demo",subject="local-demo",role="editor")])
        print("LOCAL demo key (paste into dashboard):",token,flush=True)
    else: access=Access.from_env()
    uvicorn.run(build_app(store,access,args.ranker),host="127.0.0.1",port=args.port)
if __name__=="__main__": main()

"""FastAPI interface generated from registered models. Loopback-only demo entry point."""
from pathlib import Path
from fastapi import FastAPI, Header, Depends, Query, Request
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict, Field
from typing import Any
import json
from . import __version__
from .access import Access
from .errors import HarborError, Forbidden, Invalid
from .retrieval import search

class Change(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    revision:int=Field(ge=1)
    changes:dict[str,Any]

def build_app(store,access:Access, executable=None):
    app=FastAPI(title="SchemaHarbor | Model-driven data platform",version=__version__)
    def identity(authorization:str|None=Header(default=None)):
        if not authorization or not authorization.startswith("Bearer "): raise Forbidden("Bearer credential required")
        return access.authenticate(authorization[7:])
    @app.exception_handler(HarborError)
    def harbor_error(request,exc):
        return JSONResponse(status_code=exc.status,content={"error":str(exc)})
    @app.exception_handler(RequestValidationError)
    def bad_request(request,exc):
        return JSONResponse(status_code=422,content={"error":"invalid request"})
    def filters(raw:str):
        try: v=json.loads(raw)
        except (ValueError,TypeError): raise Invalid("invalid filter JSON") from None
        if not isinstance(v,dict): raise Invalid("filters must be an object")
        return v
    @app.get("/health")
    def health(): return {"status":"ok","version":__version__}
    @app.get("/",response_class=HTMLResponse)
    def home(): return Path(__file__).with_name("dashboard.html").read_text()
    @app.get("/api/models")
    def schemas(p=Depends(identity)):
        return {name:spec.schema() for name,spec in store.registry.items()}
    @app.get("/api/{collection}/documents")
    def listing(collection:str, where:str="{}", limit:int=Query(50,ge=1,le=100),after:str|None=None,p=Depends(identity)):
        return store.list(p,collection,filters(where),limit,after)
    @app.post("/api/{collection}/documents",status_code=201)
    def create(collection:str,body:dict[str,Any],p=Depends(identity)): return store.create(p,collection,body)
    @app.get("/api/{collection}/documents/{identifier}")
    def get(collection:str,identifier:str,p=Depends(identity)): return store.get(p,collection,identifier)
    @app.patch("/api/{collection}/documents/{identifier}")
    def patch(collection:str,identifier:str,body:Change,p=Depends(identity)): return store.patch(p,collection,identifier,body.revision,body.changes)
    @app.delete("/api/{collection}/documents/{identifier}")
    def delete(collection:str,identifier:str,revision:int=Query(ge=1),p=Depends(identity)):
        return store.deletion(p,collection,identifier,revision)
    @app.post("/api/{collection}/documents/{identifier}/restore")
    def restore(collection:str,identifier:str,revision:int=Query(ge=1),p=Depends(identity)):
        return store.deletion(p,collection,identifier,revision,True)
    @app.get("/api/{collection}/analytics")
    def analytics(collection:str,group:str,measure:str,where:str="{}",p=Depends(identity)):
        return store.aggregate(p,collection,group,measure,filters(where))
    @app.get("/api/{collection}/search")
    def find(collection:str,q:str,k:int=Query(5,ge=1,le=50),p=Depends(identity)):
        return search(store,p,collection,q,k,executable)
    @app.get("/api/audit")
    def audit(limit:int=Query(50,ge=1,le=100),p=Depends(identity)):
        return store.audit(p,limit)
    return app

"""Read-only MCP stdio tools bound to one configured reader principal.
The tool interface exposes public fields only, never unrestricted SQL.
"""
import os
from mcp.server.fastmcp import FastMCP
from .access import Access
from .store import Store
from .retrieval import search

def build_mcp(store,p,executable=None):
    if p.role!="reader": raise ValueError("MCP requires a reader principal")
    mcp=FastMCP("SchemaHarbor")
    @mcp.tool()
    def list_models()->dict:
        """Inspect public model fields and allowable query dimensions."""
        return {n:s.schema() for n,s in store.registry.items()}
    @mcp.tool()
    def list_documents(collection:str,limit:int=20,after:str|None=None)->dict:
        """List scoped non-deleted documents, returning public fields only."""
        return store.list(p,collection,limit=limit,after=after)
    @mcp.tool()
    def search_documents(collection:str,query:str,k:int=5)->dict:
        """Find relevant documents using deterministic hashed TF-IDF similarity."""
        return search(store,p,collection,query,k,executable)
    @mcp.tool()
    def group_metrics(collection:str,group:str,measure:str)->list[dict]:
        """Aggregate allowed numeric measures into model-defined categories."""
        return store.aggregate(p,collection,group,measure)
    return mcp

def main():
    p=Access.from_env().authenticate(os.environ["HARBOR_MCP_KEY"])
    build_mcp(Store(os.environ["HARBOR_DB"]),p,os.environ.get("HARBOR_RANKER")).run(transport="stdio")
if __name__=="__main__": main()

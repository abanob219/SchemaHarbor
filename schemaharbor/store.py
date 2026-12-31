"""SQLite-backed typed documents: durable versions, transactions and scoped querying."""
from __future__ import annotations
import json,sqlite3,uuid
from datetime import datetime,timezone
from contextlib import contextmanager
from pydantic import ValidationError
from .models import REGISTRY
from .errors import Missing, Conflict, Invalid

def now(): return datetime.now(timezone.utc).isoformat()
def dump(x): return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False)

DDL="""
CREATE TABLE IF NOT EXISTS documents (
 tenant TEXT NOT NULL, collection TEXT NOT NULL, id TEXT NOT NULL,
 rev INTEGER NOT NULL CHECK(rev>0), body TEXT NOT NULL CHECK(json_valid(body)),
 created TEXT NOT NULL, updated TEXT NOT NULL, deleted TEXT,
 PRIMARY KEY(tenant,collection,id)
);
CREATE INDEX IF NOT EXISTS documents_listing
 ON documents(tenant, collection, deleted, id);
CREATE TABLE IF NOT EXISTS audit (
 seq INTEGER PRIMARY KEY AUTOINCREMENT, tenant TEXT NOT NULL,
 collection TEXT NOT NULL,id TEXT NOT NULL, rev INTEGER NOT NULL,
 subject TEXT NOT NULL, operation TEXT NOT NULL, changed TEXT NOT NULL,
 at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS audit_tenant ON audit(tenant,seq);
"""
class Store:
    def __init__(self,path,registry=REGISTRY):
        self.path=str(path); self.registry=registry
        with self.connection() as db:
            db.executescript(DDL)
    @contextmanager
    def connection(self,write=False):
        db=sqlite3.connect(self.path,timeout=8)
        db.row_factory=sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA journal_mode=WAL")
            if write: db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        except: db.rollback(); raise
        finally: db.close()
    def spec(self, collection):
        if collection not in self.registry: raise Missing("unknown collection")
        return self.registry[collection]
    def _validate(self,spec,body):
        try: return spec.validate(body)
        except ValidationError as exc:
            # Do not echo rejected input, especially fields designated private.
            errors=[{"field":".".join(map(str,e["loc"])),"type":e["type"]}
                    for e in exc.errors(include_input=False,include_context=False,include_url=False)]
            raise Invalid(dump(errors)) from None
    def _view(self, row, spec):
        return {"id":row["id"],"revision":row["rev"],"created":row["created"],
                "updated":row["updated"],"deleted":row["deleted"],
                "data":spec.project(json.loads(row["body"]))}
    def _row(self,db,p,c,i,deleted=False):
        sql="SELECT * FROM documents WHERE tenant=? AND collection=? AND id=?"
        if not deleted: sql+=" AND deleted IS NULL"
        row=db.execute(sql,(p.tenant,c,i)).fetchone()
        if row is None: raise Missing("document not found")
        return row
    def _audit(self,db,p,c,i,rev,operation,changed,at):
        # Event payload contains field names only, not values.
        db.execute("INSERT INTO audit(tenant,collection,id,rev,subject,operation,changed,at) VALUES(?,?,?,?,?,?,?,?)",
                   (p.tenant,c,i,rev,p.subject,operation,dump(sorted(changed)),at))
    def create(self,p,c,body):
        p.require_write(); spec=self.spec(c); data=self._validate(spec,body)
        i=uuid.uuid4().hex; at=now()
        with self.connection(True) as db:
            db.execute("INSERT INTO documents VALUES(?,?,?,?,?,?,?,NULL)",
                       (p.tenant,c,i,1,dump(data),at,at))
            self._audit(db,p,c,i,1,"create",set(data)&set(spec.public),at)
            return self._view(self._row(db,p,c,i),spec)
    def get(self,p,c,i):
        spec=self.spec(c)
        with self.connection() as db: return self._view(self._row(db,p,c,i),spec)
    def patch(self,p,c,i,revision,changes):
        p.require_write(); spec=self.spec(c)
        if not isinstance(changes,dict) or not changes: raise Invalid("changes must be a non-empty object")
        with self.connection(True) as db:
            row=self._row(db,p,c,i)
            if row["rev"]!=revision: raise Conflict("stale revision")
            old=json.loads(row["body"]); new=self._validate(spec,{**old,**changes})
            changed={k for k in new if old.get(k)!=new[k]}
            if not changed: return self._view(row,spec)
            at=now()
            db.execute("UPDATE documents SET body=?,rev=rev+1,updated=? WHERE tenant=? AND collection=? AND id=?",
                       (dump(new),at,p.tenant,c,i))
            self._audit(db,p,c,i,revision+1,"patch",changed&set(spec.public),at)
            return self._view(self._row(db,p,c,i),spec)
    def deletion(self,p,c,i,revision,restore=False):
        p.require_write(); spec=self.spec(c)
        with self.connection(True) as db:
            row=self._row(db,p,c,i,deleted=True)
            if row["rev"]!=revision: raise Conflict("stale revision")
            if bool(row["deleted"]) != restore: raise Conflict("invalid lifecycle transition")
            at=now()
            db.execute("UPDATE documents SET deleted=?,updated=?,rev=rev+1 WHERE tenant=? AND collection=? AND id=?",
                       (None if restore else at,at,p.tenant,c,i))
            self._audit(db,p,c,i,revision+1,"restore" if restore else "delete",[],at)
            return self._view(self._row(db,p,c,i,deleted=True),spec)
    def _where(self,p,c,filters=None):
        spec=self.spec(c); query="tenant=? AND collection=? AND deleted IS NULL"; args=[p.tenant,c]
        filters=filters or {}
        if not isinstance(filters,dict) or len(filters)>8: raise Invalid("invalid filters")
        for field,value in filters.items():
            if field not in spec.groups and field not in spec.measures:
                raise Invalid("field not filterable")
            if not isinstance(value,(str,bool,int,float)) or (isinstance(value,str) and len(value)>180):
                raise Invalid("invalid filter value")
            query+=" AND json_extract(body, ?) = ?"; args += ["$."+field,value]
        return query,args
    def list(self,p,c,filters=None,limit=50,after=None):
        spec=self.spec(c); where,args=self._where(p,c,filters)
        if type(limit)!=int or not 1<=limit<=100: raise Invalid("limit must be 1–100")
        if after is not None: where+=" AND id > ?"; args.append(after)
        with self.connection() as db:
            rows=db.execute("SELECT * FROM documents WHERE "+where+" ORDER BY id LIMIT ?",[*args,limit+1]).fetchall()
        return {"items":[self._view(r,spec) for r in rows[:limit]],
                "next":rows[limit-1]["id"] if len(rows)>limit else None}
    def aggregate(self,p,c,group,measure,filters=None):
        spec=self.spec(c)
        if group not in spec.groups or measure not in spec.measures: raise Invalid("unsupported aggregate")
        where,args=self._where(p,c,filters)
        sql="""SELECT json_extract(body,?) AS bucket, count(*) AS count,
            sum(json_extract(body,?)) AS total, avg(json_extract(body,?)) AS average
            FROM documents WHERE """+where+" GROUP BY bucket ORDER BY count DESC,bucket LIMIT 100"
        with self.connection() as db:
            rows=db.execute(sql,["$."+group,"$."+measure,"$."+measure,*args]).fetchall()
        return [dict(r) for r in rows]
    def search_rows(self,p,c, maximum=5000):
        spec=self.spec(c)
        with self.connection() as db:
            rows=db.execute("SELECT * FROM documents WHERE tenant=? AND collection=? AND deleted IS NULL ORDER BY id LIMIT ?",(p.tenant,c,maximum+1)).fetchall()
        if len(rows)>maximum: raise Invalid("search collection exceeds local scan budget")
        return [self._view(r,spec) for r in rows]
    def audit(self,p,limit=50):
        if type(limit)!=int or not 1<=limit<=100: raise Invalid("limit must be 1–100")
        with self.connection() as db:
            rows=db.execute("SELECT seq,collection,id,rev,subject,operation,changed,at FROM audit WHERE tenant=? ORDER BY seq DESC LIMIT ?",(p.tenant,limit)).fetchall()
        return [{**dict(r),"changed":json.loads(r["changed"])} for r in rows]

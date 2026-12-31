import asyncio,json,random,threading,tempfile,unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
from schemaharbor.access import Principal, Access
from schemaharbor.api import build_app
from schemaharbor.store import Store
from schemaharbor.errors import Conflict,Missing,Invalid,Forbidden
from schemaharbor.retrieval import vectorize,reference,native,search
from schemaharbor.demo import seed
from schemaharbor.mcp_server import build_mcp

RANKER=Path("build/rank").resolve()
KEY="test-editor-credential-not-production"
READER="test-reader-credential-not-production"
OTHER="test-other-tenant-credential-not-production"
def ticket(title="Gateway network timeout",**kw):
    return dict(title=title,description="network service warning",team="network",hours=2.0,
                customer_email="private@example.invalid",confidential_note="secret-fixture",**kw)

class PlatformTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.store=Store(Path(self.temp.name)/"test.db")
        self.editor=Principal("a","test-editor","editor")
        self.reader=Principal("a","test-reader","reader")
        self.other=Principal("b","test-editor-b","editor")
        self.access=Access([dict(key=KEY,tenant="a",subject="alice",role="editor"),
                            dict(key=READER,tenant="a",subject="viewer",role="reader"),
                            dict(key=OTHER,tenant="b",subject="bob",role="editor")])
        self.client=TestClient(build_app(self.store,self.access,RANKER))
    def tearDown(self):
        self.client.close();self.temp.cleanup()
    def headers(self,key=KEY): return {"Authorization":"Bearer "+key}
    def test_schema_private_fields(self):
        spec=self.store.spec("tickets").schema()
        self.assertNotIn("customer_email",spec["fields"])
        self.assertEqual(spec["write_only"],["confidential_note","customer_email"])
    def test_create_read_and_persistence(self):
        row=self.store.create(self.editor,"tickets",ticket())
        self.assertEqual(row["revision"],1)
        self.assertNotIn("customer_email",row["data"])
        self.assertEqual(Store(self.store.path).get(self.reader,"tickets",row["id"]),row)
    def test_strict_validation(self):
        for invalid in [{"hours":-1},{"hours":"2"},{"title":""},{"bogus":"x"},{"priority":"unknown"},{"status":False}]:
            with self.subTest(invalid=invalid),self.assertRaises(Invalid):self.store.create(self.editor,"tickets",{**ticket(),**invalid})
    def test_error_does_not_echo_input(self):
        with self.assertRaises(Invalid) as e:self.store.create(self.editor,"tickets",{**ticket(),"hours":"secret-error"})
        self.assertNotIn("secret-error",str(e.exception))
    def test_reader_cannot_write(self):
        with self.assertRaises(Forbidden):self.store.create(self.reader,"tickets",ticket())
    def test_auth(self):
        self.assertEqual(self.access.authenticate(KEY).tenant,"a")
        with self.assertRaises(Forbidden):self.access.authenticate("wrong")
        self.assertEqual(self.client.get("/api/models").status_code,403)
    def test_tenant_isolation_across_operations(self):
        row=self.store.create(self.editor,"tickets",ticket())
        with self.assertRaises(Missing):self.store.get(self.other,"tickets",row["id"])
        with self.assertRaises(Missing):self.store.patch(self.other,"tickets",row["id"],1,{"title":"no"})
        with self.assertRaises(Missing):self.store.deletion(self.other,"tickets",row["id"],1)
        self.assertEqual(self.store.list(self.other,"tickets")["items"],[])
        self.assertEqual(self.store.audit(self.other),[])
        self.assertEqual(self.store.aggregate(self.other,"tickets","team","hours"),[])
        self.assertEqual(search(self.store,self.other,"tickets","network")["hits"],[])
    def test_optimistic_revision_and_noop(self):
        x=self.store.create(self.editor,"tickets",ticket())
        unchanged=self.store.patch(self.editor,"tickets",x["id"],1,{"title":x["data"]["title"]})
        self.assertEqual(unchanged["revision"],1)
        x=self.store.patch(self.editor,"tickets",x["id"],1,{"priority":"critical"})
        self.assertEqual(x["revision"],2)
        with self.assertRaises(Conflict):self.store.patch(self.editor,"tickets",x["id"],1,{"priority":"low"})
        self.assertEqual(len(self.store.audit(self.reader)),2)
    def test_concurrent_revision(self):
        row=self.store.create(self.editor,"tickets",ticket())
        b=threading.Barrier(2)
        def patch(priority):
            b.wait()
            try:return self.store.patch(self.editor,"tickets",row["id"],1,{"priority":priority})["revision"]
            except Conflict:return "conflict"
        with ThreadPoolExecutor(2) as pool: results=list(pool.map(patch,["low","high"]))
        self.assertCountEqual(results,[2,"conflict"])
    def test_lifecycle(self):
        x=self.store.create(self.editor,"tickets",ticket())
        gone=self.store.deletion(self.editor,"tickets",x["id"],1)
        self.assertEqual(gone["revision"],2)
        self.assertIsNotNone(gone["deleted"])
        with self.assertRaises(Missing): self.store.get(self.reader,"tickets",x["id"])
        self.assertEqual(self.store.list(self.reader,"tickets")["items"],[])
        self.assertEqual(self.store.aggregate(self.reader,"tickets","team","hours"),[])
        restored=self.store.deletion(self.editor,"tickets",x["id"],2,True)
        self.assertIsNone(restored["deleted"])
        self.assertEqual(restored["revision"],3)
        with self.assertRaises(Conflict): self.store.deletion(self.editor,"tickets",x["id"],3,True)
    def test_audit_redaction(self):
        x=self.store.create(self.editor,"tickets",ticket())
        self.store.patch(self.editor,"tickets",x["id"],1,{"customer_email":"next@example.invalid","status":"resolved"})
        audit=json.dumps(self.store.audit(self.reader))
        for private in ("private@example.invalid","next@example.invalid","secret-fixture","customer_email","confidential_note"):
            self.assertNotIn(private,audit)
        self.assertIn("status",audit)
    def test_filters_and_aggregate(self):
        for p in ("low","high","low"): self.store.create(self.editor,"tickets",ticket(priority=p))
        result=self.store.aggregate(self.reader,"tickets","priority","hours")
        self.assertEqual(result,[dict(bucket="low",count=2,total=4.0,average=2.0),dict(bucket="high",count=1,total=2.0,average=2.0)])
        self.assertEqual(len(self.store.list(self.reader,"tickets",{"priority":"high"})["items"]),1)
        for filters in [{"customer_email":"private@example.invalid"},{"title":"network"},{"priority' OR 1=1--":"low"}]:
            with self.assertRaises(Invalid): self.store.list(self.reader,"tickets",filters)
        self.assertEqual(self.store.list(self.reader,"tickets",{"priority":"x' OR 1=1--"})["items"],[])
    def test_pagination_without_overlap(self):
        expected={self.store.create(self.editor,"tickets",ticket(f"row {i}"))["id"] for i in range(23)}
        after=None; seen=[]
        while True:
            page=self.store.list(self.reader,"tickets",limit=7,after=after)
            seen.extend(x["id"] for x in page["items"]);after=page["next"]
            if not after:break
        self.assertEqual(set(seen),expected);self.assertEqual(len(seen),23)
    def test_search_relevance_and_public_only(self):
        relevant=self.store.create(self.editor,"tickets",ticket())
        self.store.create(self.editor,"tickets",dict(title="Cooling fan",description="temperature warning",customer_email="gateway@example.invalid",confidential_note="gateway",hours=2.0))
        hits=search(self.store,self.reader,"tickets","gateway network timeout",5,RANKER)
        self.assertEqual(hits["engine"],"cpp")
        self.assertEqual(hits["hits"][0]["id"],relevant["id"])
        self.assertNotIn("customer_email",json.dumps(hits))
    def test_native_matches_reference(self):
        rng=random.Random(19)
        for n in (0,1,17,100):
            docs=[[rng.randrange(0,7) for _ in range(31)] for _ in range(n)]
            q=[rng.randrange(0,7) for _ in range(31)]
            ref=reference(docs,q,5);got=native(docs,q,5,RANKER)
            self.assertEqual([i for i,_ in ref],[i for i,_ in got])
            for (_,a),(_,b) in zip(ref,got):self.assertAlmostEqual(a,b,places=12)
        self.assertEqual([i for i,_ in native([[1,0]]*12,[1,0],4,RANKER)],[0,1,2,3])
    def test_api_workflow(self):
        h=self.headers()
        self.assertEqual(self.client.get("/health").json()["status"],"ok")
        self.assertIn("SchemaHarbor",self.client.get("/").text)
        r=self.client.post("/api/tickets/documents",json=ticket(),headers=h)
        self.assertEqual(r.status_code,201);i=r.json()["id"]
        self.assertEqual(self.client.get("/api/tickets/documents/"+i,headers=self.headers(OTHER)).status_code,404)
        self.assertEqual(self.client.patch("/api/tickets/documents/"+i,json={"revision":1,"changes":{"status":"resolved"}},headers=self.headers(READER)).status_code,403)
        self.assertEqual(self.client.patch("/api/tickets/documents/"+i,json={"revision":1,"changes":{"status":"resolved"}},headers=h).status_code,200)
        self.assertEqual(self.client.delete("/api/tickets/documents/"+i+"?revision=1",headers=h).status_code,409)
        self.assertEqual(self.client.delete("/api/tickets/documents/"+i+"?revision=2",headers=h).status_code,200)
        self.assertEqual(self.client.post("/api/tickets/documents/"+i+"/restore?revision=3",headers=h).status_code,200)
        self.assertEqual(self.client.get("/api/tickets/analytics?group=team&measure=hours",headers=h).status_code,200)
    def test_mcp_read_only_contract(self):
        mcp=build_mcp(self.store,self.reader,RANKER)
        self.assertEqual({t.name for t in asyncio.run(mcp.list_tools())},{"list_models","list_documents","search_documents","group_metrics"})
        with self.assertRaises(ValueError):build_mcp(self.store,self.editor)
    def test_seed_is_idempotent(self):
        self.assertTrue(seed(self.store,14))
        self.assertFalse(seed(self.store,14))
        p=Principal("demo","test","reader")
        self.assertEqual(sum(x["count"] for x in self.store.aggregate(p,"tickets","team","hours")),14)

if __name__=="__main__":unittest.main()

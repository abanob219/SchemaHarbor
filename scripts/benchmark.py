"""Deterministic synthetic benchmark with agreement checks; no live customer data."""
import json,random,tempfile,time,statistics,sys
from pathlib import Path
from schemaharbor.store import Store
from schemaharbor.access import Principal
from schemaharbor.demo import seed
from schemaharbor.retrieval import native,reference,vectorize,search
def measure(func,repeat=15):
    vals=[]; out=None
    for _ in range(repeat):
        t=time.perf_counter();out=func();vals.append((time.perf_counter()-t)*1000)
    return out,round(statistics.median(vals),3)
def main():
    n=int(sys.argv[1]) if len(sys.argv)>1 else 2000
    ranker=Path("build/rank").resolve()
    with tempfile.TemporaryDirectory() as temp:
        s=Store(Path(temp)/"bench.db")
        p=Principal("demo","benchmark","reader")
        t=time.perf_counter();seed(s,n);seed_ms=round((time.perf_counter()-t)*1000,3)
        rows=s.search_rows(p,"tickets")
        texts=[" ".join(str(r["data"][field]) for field in s.spec("tickets").text) for r in rows]
        *docs,q=vectorize([*texts,"gateway timeout network"])
        a,py_ms=measure(lambda:reference(docs,q,10))
        b,cpp_ms=measure(lambda:native(docs,q,10,ranker))
        assert [i for i,_ in a]==[i for i,_ in b]
        error=max(abs(x[1]-y[1]) for x,y in zip(a,b))
        assert error<1e-10
        groups,aggregate_ms=measure(lambda:s.aggregate(p,"tickets","team","hours"))
        assert sum(g["count"] for g in groups)==n
        result,search_ms=measure(lambda:search(s,p,"tickets","gateway timeout network",10,ranker),5)
        report={"synthetic_tickets":n,"synthetic_assets":max(1,n//5),"feature_dimensions":128,
            "seed_ms":seed_ms,"aggregate_median_ms":aggregate_ms,"python_ranking_median_ms":py_ms,
            "native_subprocess_ranking_median_ms":cpp_ms,"end_to_end_native_search_median_ms":search_ms,
            "top10_identical":True,"max_score_difference":error,
            "top10_gateway_titles":sum("Gateway" in h["data"]["title"] for h in result["hits"]),
            "method":"warm local SQLite, fixed synthetic generator seed 42; subprocess timing includes serialization and startup; no speedup claim"}
    path=Path("docs/benchmark.json");path.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()

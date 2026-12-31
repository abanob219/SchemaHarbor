"""Deterministic TF-IDF feature hashing + optional native bounded heap ranking."""
from collections import Counter
import hashlib, math, re, subprocess
from pathlib import Path
from .errors import Invalid

DIM=128
def vectorize(texts, dim=DIM):
    tokens=[Counter(int.from_bytes(hashlib.blake2b(t.encode(),digest_size=4).digest(),"big") % dim
                    for t in re.findall(r"[a-z0-9]+", text.lower())) for text in texts]
    # Query is last; document frequencies are fitted only on stored documents.
    df=Counter(i for counts in tokens[:-1] for i in counts)
    n=max(1,len(tokens)-1)
    return [[(1+math.log(c[i]))*(math.log((n+1)/(df[i]+1))+1) if c[i] else 0.
             for i in range(dim)] for c in tokens]
def reference(docs,q,k):
    qn=math.sqrt(sum(x*x for x in q)); hits=[]
    for i,d in enumerate(docs):
        dn=math.sqrt(sum(x*x for x in d))
        if not qn or not dn: continue
        s=sum(x*y for x,y in zip(q,d))/(qn*dn)
        if s>0: hits.append((i,s))
    return sorted(hits,key=lambda h:(-h[1],h[0]))[:k]
def native(docs,q,k,executable):
    payload=f"{len(docs)} {len(q)} {k}\n"+"\n".join(" ".join(map(str,v)) for v in [q,*docs])
    result=subprocess.run([str(executable)],input=payload,text=True,capture_output=True,check=True,timeout=12)
    hits=[]
    for line in result.stdout.splitlines():
        i,s=line.split(); i=int(i); s=float(s)
        if not 0<=i<len(docs) or not math.isfinite(s) or s<=0: raise RuntimeError("invalid ranking response")
        hits.append((i,s))
    if len(hits)>k or len({i for i,_ in hits})!=len(hits): raise RuntimeError("invalid ranking response")
    return hits
def search(store,p,c,query,k=5,executable=None):
    if not isinstance(query,str) or not query.strip() or len(query)>300: raise Invalid("invalid query")
    if type(k)!=int or not 1<=k<=50: raise Invalid("k must be 1–50")
    rows=store.search_rows(p,c); spec=store.spec(c)
    texts=[" ".join(str(r["data"][f]) for f in spec.text) for r in rows]
    *docs,q=vectorize([*texts,query])
    exe=Path(executable) if executable else None
    hits=native(docs,q,k,exe) if exe and exe.is_file() else reference(docs,q,k)
    return {"engine":"cpp" if exe and exe.is_file() else "python","candidates":len(rows),
        "hits":[{**rows[i],"score":round(s,6)} for i,s in hits]}

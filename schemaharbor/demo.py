"""Reproducible synthetic maintenance dataset; no real customer information."""
import random
from .access import Principal

def seed(store,n=1000,seed_value=42):
    if not 1<=n<=5000: raise ValueError("n must be 1–5000")
    p=Principal("demo","seed","editor"); r=random.Random(seed_value)
    if store.list(p,"tickets",limit=1)["items"] or store.list(p,"assets",limit=1)["items"]: return False
    cases=[
      ("Gateway offline","Network uplink timeout gateway packet loss","network"),
      ("Cooling system warning","Cooling fan vibration temperature warning","facilities"),
      ("Storage capacity alert","Database storage disk capacity exceeded","platform"),
      ("Sensor battery depleted","Wireless sensor battery low telemetry gap","facilities"),
      ("Authentication error","Service login session expired configuration","platform"),
      ("Latency regression","API slow request queue network latency","network"),
      ("Backup job failed","Database backup expired snapshot storage","platform"),
    ]
    for i in range(n):
        title,desc,team=cases[i%len(cases)]
        store.create(p,"tickets",{"title":f"{title} · {i+1:04}","description":desc,
        "team":team,"priority":r.choices(["low","medium","high","critical"],[3,5,2,1])[0],
        "status":r.choices(["open","triage","resolved"],[4,2,6])[0],"hours":round(r.uniform(0.5,24),2),
        "customer_email":f"synthetic-{i}@example.invalid","confidential_note":"generated fixture"})
    for i in range(max(1,n//5)):
        kind=r.choice(["sensor","gateway","server","workstation"])
        store.create(p,"assets",{"label":f"{kind.title()} {i+1:04}","kind":kind,
        "site":r.choice(["north","south","east"]),"cost":round(r.uniform(30,6000),2),
        "serial":f"SYNTHETIC-{i}","active":r.random()>.1})
    return True

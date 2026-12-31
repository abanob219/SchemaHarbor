"""Explicit local/demo principals; never treat an arbitrary tenant header as identity."""
import hashlib, hmac, json, os
from dataclasses import dataclass
from .errors import Forbidden

@dataclass(frozen=True)
class Principal:
    tenant: str
    subject: str
    role: str
    def require_write(self):
        if self.role != "editor":
            raise Forbidden("write access required")

class Access:
    def __init__(self, config):
        self._entries=[]
        seen=set()
        for item in config:
            key,tenant,subject,role=(item[k] for k in ("key","tenant","subject","role"))
            if not isinstance(key,str) or len(key)<24 or key in seen or role not in ("reader","editor") or not all(isinstance(v,str) and 0<len(v)<=80 for v in (tenant,subject)):
                raise ValueError("invalid credential configuration")
            seen.add(key)
            self._entries.append((hashlib.sha256(key.encode()).digest(),Principal(tenant,subject,role)))
    @classmethod
    def from_env(cls):
        return cls(json.loads(os.environ["HARBOR_PRINCIPALS"]))
    def authenticate(self, key):
        if not isinstance(key,str) or not key or len(key)>2048:
            raise Forbidden("invalid credentials")
        given=hashlib.sha256(key.encode()).digest()
        found=None
        for expected,principal in self._entries:
            if hmac.compare_digest(expected,given):
                found=principal
        if found is None: raise Forbidden("invalid credentials")
        return found

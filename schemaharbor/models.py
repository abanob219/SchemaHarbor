"""Single-source typed schema with explicit public, queryable and analytic fields."""
from __future__ import annotations
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, SecretStr

class Document(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)

class Ticket(Document):
    title: Annotated[str, Field(min_length=1, max_length=180)]
    description: Annotated[str, Field(max_length=1200)] = ""
    priority: Literal["low","medium","high","critical"] = "medium"
    status: Literal["open","triage","resolved"] = "open"
    team: Annotated[str, Field(min_length=1, max_length=50)] = "operations"
    hours: Annotated[float, Field(ge=0, le=10000)] = 0.0
    customer_email: Annotated[str, Field(min_length=3,max_length=254)]
    confidential_note: SecretStr = SecretStr("")

class Asset(Document):
    label: Annotated[str, Field(min_length=1,max_length=180)]
    kind: Literal["sensor","gateway","server","workstation"]
    site: Annotated[str, Field(min_length=1,max_length=80)]
    cost: Annotated[float, Field(ge=0,le=1e9)]
    active: bool = True
    serial: Annotated[str, Field(min_length=1,max_length=100)]

class ModelSpec:
    def __init__(self, model, *, private=(), groups=(), measures=(), text=()):
        self.model=model
        self.private=frozenset(private)
        self.groups=frozenset(groups)
        self.measures=frozenset(measures)
        self.text=tuple(text)
        self.public=tuple(k for k in model.model_fields if k not in self.private)
        assert (self.groups|self.measures|frozenset(self.text)) <= set(self.public)
    def validate(self, payload):
        doc=self.model.model_validate(payload)
        return {k: (v.get_secret_value() if isinstance(v,SecretStr) else v)
                for k,v in doc}
    def project(self, data):
        return {k:data[k] for k in self.public}
    def schema(self):
        s=self.model.model_json_schema()
        return {"fields":{k:v for k,v in s["properties"].items() if k in self.public},
                "required":[k for k in s.get("required",[]) if k in self.public],
                "write_only":sorted(self.private), "groups":sorted(self.groups),
                "measures":sorted(self.measures),"text_fields":list(self.text)}

REGISTRY={
    "tickets":ModelSpec(Ticket,private=("customer_email","confidential_note"),
        groups=("priority","status","team"),measures=("hours",),text=("title","description")),
    "assets":ModelSpec(Asset,private=("serial",),groups=("kind","site","active"),
        measures=("cost",),text=("label","kind","site")),
}

from typing import Literal

from pydantic import BaseModel


class SearchResult(BaseModel):
    type: Literal["area", "installation", "kpi", "asset", "project", "contract", "employee", "process"]
    code: str
    title: str
    subtitle: str
    href: str


class SearchResponse(BaseModel):
    query: str
    results: list[SearchResult]

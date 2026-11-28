"""数据模型：论文条目。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Paper:
    id: str
    title: str
    authors: list[str]
    year: int
    venue: str
    abstract: str
    method: str
    dataset: str
    key_result: str
    limitation: str
    keywords: list[str]
    citations: int

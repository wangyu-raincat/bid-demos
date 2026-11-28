"""加权检索：标题 / 关键词 / 摘要三段打分。"""

from __future__ import annotations

import re

from .model import Paper


def _tokenize(text: str) -> set[str]:
    """按非字母数字字符分词，并返回去重后的小写词元。"""
    return {
        match.group(0).lower()
        for match in re.finditer(r"[^\W_]+", text, flags=re.UNICODE)
    }


def search(
    corpus: Sequence[Paper], query: str, top_k: int = 5
) -> list[tuple[Paper, int]]:
    """按标题、关键词和摘要中的查询词命中数检索论文。"""
    if top_k <= 0:
        return []

    query_tokens = _tokenize(query)
    if not query_tokens:
        return []

    results: list[tuple[Paper, int]] = []
    for paper in corpus:
        title_hits = len(query_tokens & _tokenize(paper.title))
        keyword_hits = len(query_tokens & _tokenize(" ".join(paper.keywords)))
        abstract_hits = len(query_tokens & _tokenize(paper.abstract))
        score = 3 * title_hits + 2 * keyword_hits + abstract_hits

        if score > 0:
            results.append((paper, score))

    results.sort(
        key=lambda result: (
            -result[1],
            -result[0].citations,
            -result[0].year,
            result[0].id,
        )
    )
    return results[:top_k]

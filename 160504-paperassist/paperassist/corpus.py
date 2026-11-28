"""语料加载与校验：从 JSON 文件读入论文库。"""

from __future__ import annotations

import json
from pathlib import Path

from .model import Paper


_REQUIRED_FIELDS = {
    "id",
    "title",
    "authors",
    "year",
    "venue",
    "abstract",
    "method",
    "dataset",
    "key_result",
    "limitation",
    "keywords",
    "citations",
}


def load_corpus(path: str | Path) -> list[Paper]:
    """从 JSON 文件加载论文语料库。"""
    corpus_path = Path(path)
    with corpus_path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, list):
        raise ValueError("语料库顶层必须是 JSON 数组")

    papers: list[Paper] = []
    seen_ids: set[str] = set()

    for index, item in enumerate(data, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"第 {index} 条记录必须是对象")

        missing = _REQUIRED_FIELDS - item.keys()
        if missing:
            fields = "、".join(sorted(missing))
            raise ValueError(f"第 {index} 条记录缺少字段：{fields}")

        if not isinstance(item["authors"], list) or not all(
            isinstance(author, str) for author in item["authors"]
        ):
            raise ValueError(f"第 {index} 条记录的 authors 必须是字符串数组")
        if not isinstance(item["keywords"], list) or not all(
            isinstance(keyword, str) for keyword in item["keywords"]
        ):
            raise ValueError(f"第 {index} 条记录的 keywords 必须是字符串数组")

        try:
            paper = Paper(
                id=str(item["id"]),
                title=str(item["title"]),
                authors=list(item["authors"]),
                year=int(item["year"]),
                venue=str(item["venue"]),
                abstract=str(item["abstract"]),
                method=str(item["method"]),
                dataset=str(item["dataset"]),
                key_result=str(item["key_result"]),
                limitation=str(item["limitation"]),
                keywords=list(item["keywords"]),
                citations=int(item["citations"]),
            )
        except (TypeError, ValueError) as exc:
            raise ValueError(f"第 {index} 条记录包含无效字段值") from exc

        if not paper.id:
            raise ValueError(f"第 {index} 条记录的 id 不能为空")
        if paper.id in seen_ids:
            raise ValueError(f"发现重复论文编号：{paper.id}")

        seen_ids.add(paper.id)
        papers.append(paper)

    return papers

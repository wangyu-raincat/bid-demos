"""文献组织产出：比较矩阵、研究简报与优先阅读清单。"""

from __future__ import annotations

import math
from collections import Counter

from .model import Paper
from .search import search


def _escape_cell(value: object) -> str:
    return str(value).replace("|", "/")


def comparison_matrix(
    corpus: Sequence[Paper], ids: Sequence[str] | None = None
) -> str:
    """构建 Markdown 格式的论文比较矩阵。"""
    selected_ids = None if ids is None else set(ids)
    papers = [
        paper
        for paper in corpus
        if selected_ids is None or paper.id in selected_ids
    ]

    lines = [
        "| 论文 | 年份 | 方法 | 数据集 | 关键结果 | 局限 |",
        "|---|---:|---|---|---|---|",
    ]
    for paper in papers:
        cells = [
            paper.title,
            paper.year,
            paper.method,
            paper.dataset,
            paper.key_result,
            paper.limitation,
        ]
        lines.append("| " + " | ".join(_escape_cell(cell) for cell in cells) + " |")

    return "\n".join(lines) + "\n"


def _method_category(paper: Paper) -> str:
    text = f"{paper.method} {' '.join(paper.keywords)}".lower()
    if "graph" in text or "图" in text:
        return "图学习"
    if "self-supervised" in text or "自监督" in text:
        return "自监督"
    if "federated" in text or "联邦" in text:
        return "联邦学习"
    if "transformer" in text or "bert" in text:
        return "预训练/Transformer"
    return "其他"


def research_brief(corpus: Sequence[Paper], topic_query: str) -> str:
    """根据检索结果生成结构化研究简报。"""
    hits = search(corpus, topic_query, top_k=5)
    papers = [paper for paper, _ in hits]

    lines = [
        f"# 研究简报：{topic_query}",
        "",
        f"## 相关文献（{len(papers)} 篇）",
    ]

    if not papers:
        lines.extend(
            [
                "无",
                "",
                "## 方法分布",
                "无",
                "",
                "## 常用数据集",
                "无",
                "",
                "## 已报告的关键结果",
                "无",
                "",
                "## 待解决问题（来自各论文局限）",
                "无",
            ]
        )
        return "\n".join(lines) + "\n"

    for paper in papers:
        lines.append(
            f"- {paper.title}（{paper.year}，{paper.venue}）— {paper.key_result}"
        )

    method_counts = Counter(_method_category(paper) for paper in papers)
    method_order = [
        "图学习",
        "自监督",
        "联邦学习",
        "预训练/Transformer",
        "其他",
    ]
    lines.extend(["", "## 方法分布"])
    for category in method_order:
        if method_counts[category]:
            lines.append(f"- {category}：{method_counts[category]} 篇")

    dataset_counts = Counter(paper.dataset for paper in papers)
    lines.extend(["", "## 常用数据集"])
    for dataset, count in sorted(
        dataset_counts.items(), key=lambda item: (-item[1], item[0])
    ):
        lines.append(f"- {dataset}：{count} 篇")

    lines.extend(["", "## 已报告的关键结果"])
    for paper in papers:
        lines.append(f"- {paper.title}: {paper.key_result}")

    lines.extend(["", "## 待解决问题（来自各论文局限）"])
    for paper in papers:
        lines.append(f"- {paper.limitation}（{paper.title}）")

    return "\n".join(lines) + "\n"


def _priority_score(paper: Paper) -> float:
    return round(math.log1p(paper.citations) + (paper.year - 2020) * 0.5, 3)


def _reading_reason(paper: Paper) -> str:
    highly_cited = paper.citations >= 100
    recent = paper.year >= 2024

    if highly_cited and recent:
        return "高被引且近期"
    if highly_cited:
        return "高被引"
    if recent:
        return "近期工作"
    return "相关工作"


def reading_list(
    corpus: Sequence[Paper], topic_query: str | None = None
) -> str:
    """生成按被引量和新近程度排序的阅读清单。"""
    if topic_query is None:
        papers = list(corpus)
    else:
        # top_k 取语料库大小，以保留所有得分大于零的匹配项。
        papers = [
            paper
            for paper, _ in search(corpus, topic_query, top_k=len(corpus))
        ]

    ranked = [(paper, _priority_score(paper)) for paper in papers]
    ranked.sort(key=lambda item: (-item[1], item[0].id))

    lines = [
        (
            f"{index}. [{score:.3f}] {paper.title}（{paper.year}）"
            f"— 建议理由：{_reading_reason(paper)}"
        )
        for index, (paper, score) in enumerate(ranked, start=1)
    ]
    return "\n".join(lines) + ("\n" if lines else "")

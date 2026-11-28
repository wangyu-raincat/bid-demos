"""命令行入口：search / matrix / brief / reading 子命令。"""

from __future__ import annotations

import argparse
import sys
from typing import Sequence

from .brief import comparison_matrix, reading_list, research_brief
from .corpus import load_corpus
from .search import search


class ChineseArgumentParser(argparse.ArgumentParser):
    """将 argparse 的错误信息和帮助标题本地化为中文。"""

    def error(self, message: str) -> None:
        self.exit(2, f"错误：{message}\n")

    def format_help(self) -> str:
        text = super().format_help()
        replacements = {
            "usage:": "用法：",
            "positional arguments:": "位置参数：",
            "options:": "选项：",
            "optional arguments:": "选项：",
        }
        for source, target in replacements.items():
            text = text.replace(source, target)
        return text


def _build_parser() -> argparse.ArgumentParser:
    parser = ChineseArgumentParser(
        prog="paperassist",
        description="离线文献检索、比较和研究简报工具",
    )
    subparsers = parser.add_subparsers(
        dest="command", title="子命令", parser_class=ChineseArgumentParser
    )
    subparsers.required = True

    search_parser = subparsers.add_parser(
        "search",
        help="检索论文",
        description="按主题词检索论文",
    )
    search_parser.add_argument("query", nargs="+", help="检索词")
    search_parser.add_argument(
        "--corpus", default="papers.json", help="语料库文件路径"
    )
    search_parser.add_argument(
        "--top", type=int, default=5, help="最多返回的结果数"
    )

    matrix_parser = subparsers.add_parser(
        "matrix",
        help="生成比较矩阵",
        description="生成 Markdown 论文比较矩阵",
    )
    matrix_parser.add_argument("--ids", help="以逗号分隔的论文编号")
    matrix_parser.add_argument(
        "--corpus", default="papers.json", help="语料库文件路径"
    )

    brief_parser = subparsers.add_parser(
        "brief",
        help="生成研究简报",
        description="根据主题生成结构化研究简报",
    )
    brief_parser.add_argument("topic", nargs="+", help="研究主题")
    brief_parser.add_argument(
        "--corpus", default="papers.json", help="语料库文件路径"
    )

    reading_parser = subparsers.add_parser(
        "reading",
        help="生成优先阅读清单",
        description="按被引量和新近程度生成阅读清单",
    )
    reading_parser.add_argument(
        "--topic", nargs="+", help="可选的主题筛选词"
    )
    reading_parser.add_argument(
        "--corpus", default="papers.json", help="语料库文件路径"
    )

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        corpus = load_corpus(args.corpus)

        if args.command == "search":
            query = " ".join(args.query)
            results = search(corpus, query, top_k=args.top)
            print(f"找到 {len(results)} 篇相关文献。")
            for index, (paper, score) in enumerate(results, start=1):
                print(
                    f"{index}. {paper.title}（{paper.year}，{paper.venue}）"
                    f"— 匹配分数：{score}"
                )

        elif args.command == "matrix":
            ids = None
            if args.ids is not None:
                ids = [
                    paper_id.strip()
                    for paper_id in args.ids.split(",")
                    if paper_id.strip()
                ]
            print(comparison_matrix(corpus, ids=ids), end="")

        elif args.command == "brief":
            topic = " ".join(args.topic)
            print(research_brief(corpus, topic), end="")

        elif args.command == "reading":
            topic = " ".join(args.topic) if args.topic else None
            output = reading_list(corpus, topic)
            if output:
                print(output, end="")
            else:
                print("没有匹配的文献。")

    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2

    return 0

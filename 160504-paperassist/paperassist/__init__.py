"""paperassist — AI 论文科研助理（文献组织原型）。

分层：model（数据模型）/ corpus（语料加载）/ search（加权检索）/
brief（矩阵、简报、阅读清单）/ backends（摘要后端接口）/ cli（命令行适配）。
"""

from .backends import ExtractiveBackend, LLMBackend, get_backend
from .brief import comparison_matrix, reading_list, research_brief
from .corpus import load_corpus
from .model import Paper
from .search import search

__all__ = [
    "Paper",
    "load_corpus",
    "search",
    "comparison_matrix",
    "research_brief",
    "reading_list",
    "LLMBackend",
    "ExtractiveBackend",
    "get_backend",
]

__version__ = "0.2.0"

"""摘要后端接口：默认抽取式实现，可替换为大模型后端。"""

from __future__ import annotations

import re


class LLMBackend:
    """可替换的摘要后端接口。"""

    def summarize(self, text: str) -> str:
        raise NotImplementedError


class ExtractiveBackend(LLMBackend):
    """仅抽取输入文本第一句的离线后端。"""

    def summarize(self, text: str) -> str:
        return re.split(r"\. |。", text, maxsplit=1)[0]


def get_backend(name: str) -> LLMBackend:
    if name == "extractive":
        return ExtractiveBackend()
    raise ValueError(f"未知摘要后端：{name}")

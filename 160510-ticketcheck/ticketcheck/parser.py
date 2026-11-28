"""操作票文本解析：从票面文本抽取结构化步骤（设备 + 动作）。"""

from __future__ import annotations

import re

from .model import Step, Ticket



ACTIONS = (
    "装设接地线",
    "拆除接地线",
    "拉开",
    "合上",
    "检查",
    "验电",
    "挂牌",
    "摘牌",
)

DEVICE_SUFFIXES = ("隔离开关", "接地刀闸", "断路器", "线路", "主变")


def _header_value(line: str, name: str) -> str:
    match = re.fullmatch(rf"\s*{re.escape(name)}\s*[：:]\s*(.*?)\s*", line)
    if not match:
        raise ValueError(f"缺少或无法识别“{name}”行")
    return match.group(1)


def _fallback_device(text: str) -> str:
    patterns = (
        r"\d+(?:\.\d+)?\s*(?:kV|KV|kv)[^\s，,。；;]*?线路",
        r"\d+号主变",
        r"\d+(?:断路器|隔离开关|接地刀闸)",
        r"[A-Za-z0-9\u4e00-\u9fff]+?(?:断路器|隔离开关|接地刀闸|线路|主变)",
    )
    for pattern in patterns:
        match = re.search(pattern, text)
        if not match:
            continue
        candidate = re.sub(r"\s+", "", match.group(0))
        for prefix in ("装设接地线", "拆除接地线", "拉开", "合上", "检查", "验电",
                       "挂牌", "摘牌", "复诵", "将", "对"):
            if candidate.startswith(prefix) and len(candidate) > len(prefix):
                candidate = candidate[len(prefix):]
        return candidate
    return ""


def match_step(text: str, devices: Sequence[str]) -> tuple[str, str]:
    """从步骤文本中提取设备和动作。"""
    normalized = re.sub(r"\s+", "", text)

    device = ""
    for candidate in sorted(devices, key=len, reverse=True):
        if re.sub(r"\s+", "", candidate) in normalized:
            device = candidate
            break

    if not device:
        device = _fallback_device(normalized)

    action = ""
    for candidate in ACTIONS:
        if candidate in normalized:
            action = candidate
            break

    return device, action


def parse_ticket(text: str) -> Ticket:
    """解析规定格式的操作票文本。"""
    lines = [line.rstrip("\r") for line in text.splitlines()]
    while lines and not lines[-1].strip():
        lines.pop()

    if len(lines) < 3:
        raise ValueError("操作票至少需要三行表头")

    ticket_id = _header_value(lines[0], "操作票编号")
    task = _header_value(lines[1], "操作任务")
    devices_text = _header_value(lines[2], "设备清单")
    devices = [
        item.strip()
        for item in re.split(r"[,，]", devices_text)
        if item.strip()
    ]

    if not ticket_id:
        raise ValueError("操作票编号不能为空")
    if not task:
        raise ValueError("操作任务不能为空")
    if not devices:
        raise ValueError("设备清单不能为空")

    steps: list[Step] = []
    seen_sequences: set[int] = set()

    for line_number, line in enumerate(lines[3:], start=4):
        if not line.strip():
            continue

        match = re.fullmatch(r"\s*(\d+)\s*[.．]\s*(.*?)\s*", line)
        if not match:
            raise ValueError(f"第{line_number}行不是有效步骤")

        seq = int(match.group(1))
        step_text = match.group(2)
        if not step_text:
            raise ValueError(f"第{line_number}行的步骤内容为空")
        if seq in seen_sequences:
            raise ValueError(f"步骤序号{seq}重复")
        seen_sequences.add(seq)

        if step_text == "许可开工":
            device, action = "", ""
        else:
            device, action = match_step(step_text, devices)

        steps.append(Step(seq, step_text, device, action))

    return Ticket(ticket_id, task, devices, steps)

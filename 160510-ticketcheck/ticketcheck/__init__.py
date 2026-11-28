"""ticketcheck — 操作票唱票智能校核核心引擎。

分层：model（数据模型）/ parser（票面解析）/ rules（安全规则）/
readback（复诵核对）/ cli（命令行适配）。
"""

from .model import ReadbackIssue, Step, Ticket, Violation
from .parser import match_step, parse_ticket
from .readback import verify_readback
from .rules import check_ticket

__all__ = [
    "Step",
    "Ticket",
    "Violation",
    "ReadbackIssue",
    "parse_ticket",
    "match_step",
    "check_ticket",
    "verify_readback",
]

__version__ = "0.2.0"

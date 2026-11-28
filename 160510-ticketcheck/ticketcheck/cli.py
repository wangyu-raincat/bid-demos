"""命令行入口：check / readback 子命令。"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Sequence

from .parser import parse_ticket
from .readback import (
    _align_readback,
    _comparable_steps,
    _operation_text,
    verify_readback,
)
from .rules import check_ticket


def _read_text(path: str) -> str:
    return Path(path).read_text(encoding="utf-8-sig")


def _print_ticket(ticket: Ticket) -> None:
    print(f"操作票编号：{ticket.ticket_id}")
    print(f"操作任务：{ticket.task}")
    print(f"设备清单：{'、'.join(ticket.devices)}")
    print("结构化步骤：")
    for step in ticket.steps:
        if step.text == "许可开工":
            print(f"  {step.seq}. 许可开工（标记）")
        else:
            print(
                f"  {step.seq}. 原文：{step.text}；"
                f"设备：{step.device or '未识别'}；"
                f"动作：{step.action or '未识别'}"
            )


def _run_check(ticket_path: str) -> int:
    ticket = parse_ticket(_read_text(ticket_path))
    violations = check_ticket(ticket)
    _print_ticket(ticket)
    print("校核结果：")
    if not violations:
        print("未发现违规，操作顺序与安全措施符合规则。")
        return 0

    for violation in violations:
        position = "票级" if violation.seq == 0 else f"步骤{violation.seq}"
        print(f"  [{violation.code}] {position}：{violation.message}")
    print(f"共发现{len(violations)}项违规。")
    return 1


def _run_readback(ticket_path: str, readback_path: str) -> int:
    ticket = parse_ticket(_read_text(ticket_path))
    readback_text = _read_text(readback_path)
    alignment, matched = _align_readback(ticket, readback_text)
    issues = verify_readback(ticket, readback_text)

    print(f"操作票编号：{ticket.ticket_id}")
    print("逐项复诵对比：")

    expected_index = 0
    spoken_index = 0
    for kind, step, entry in alignment:
        if kind != "多余":
            expected_index += 1
        if kind != "缺失":
            spoken_index += 1

        if kind == "缺失" and step is not None:
            print(
                f"  第{expected_index}项：应为"
                f"“{_operation_text(step.device, step.action)}”；"
                "复诵：缺失；结果：不一致"
            )
        elif kind == "多余" and entry is not None:
            print(
                f"  多余复诵第{spoken_index}项："
                f"“{_operation_text(entry.device, entry.action)}”；"
                "结果：不一致"
            )
        elif step is not None and entry is not None:
            same = (
                step.device == entry.device
                and step.action == entry.action
            )
            print(
                f"  第{expected_index}项：应为"
                f"“{_operation_text(step.device, step.action)}”；"
                f"复诵“{_operation_text(entry.device, entry.action)}”；"
                f"结果：{'一致' if same else '不一致'}"
            )

    print("复诵问题：")
    if not issues:
        print("未发现复诵问题，全部步骤一致。")
    else:
        for issue in issues:
            print(f"  [{issue.code}] {issue.message}")

    total = len(_comparable_steps(ticket))
    print(f"汇总：票面步骤{total}项，匹配{matched}项，问题{len(issues)}项。")
    return 0 if not issues else 1


def _usage() -> None:
    print(
        "用法：\n"
        "  python3 ticketcheck.py check <操作票文件>\n"
        "  python3 ticketcheck.py readback <操作票文件> <复诵文件>",
        file=sys.stderr,
    )


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)

    try:
        if len(args) == 2 and args[0] == "check":
            return _run_check(args[1])
        if len(args) == 3 and args[0] == "readback":
            return _run_readback(args[1], args[2])

        _usage()
        return 2
    except (OSError, UnicodeError) as exc:
        print(f"文件读取失败：{exc}", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(f"操作票格式错误：{exc}", file=sys.stderr)
        return 2

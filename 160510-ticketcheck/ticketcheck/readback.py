"""唱票复诵核对：复诵文本与票面步骤对齐比对。"""

from __future__ import annotations

import re

from .model import ReadbackIssue, Step, Ticket, _ReadbackEntry
from .parser import match_step


def _normalize_readback_line(line: str) -> str:
    line = line.strip()
    line = re.sub(r"^复诵\s*[：:]\s*", "", line)
    return re.sub(r"\s+", "", line)


def _parse_readback(
    readback_text: str, devices: Sequence[str]
) -> list[_ReadbackEntry]:
    entries: list[_ReadbackEntry] = []
    for raw_line in readback_text.splitlines():
        text = _normalize_readback_line(raw_line)
        if not text:
            continue
        device, action = match_step(text, devices)
        entries.append(_ReadbackEntry(text, device, action))
    return entries


def _comparable_steps(ticket: Ticket) -> list[Step]:
    return [
        step
        for step in ticket.steps
        if step.text != "许可开工" and (step.device or step.action)
    ]


def _pair_cost(step: Step, entry: _ReadbackEntry) -> int:
    return int(step.device != entry.device) + int(step.action != entry.action)


def _align_readback(
    ticket: Ticket, readback_text: str
) -> tuple[list[tuple[str, Step | None, _ReadbackEntry | None]], int]:
    expected = _comparable_steps(ticket)
    spoken = _parse_readback(readback_text, ticket.devices)
    rows = len(expected)
    columns = len(spoken)

    costs = [[0] * (columns + 1) for _ in range(rows + 1)]
    moves = [[""] * (columns + 1) for _ in range(rows + 1)]

    for row in range(1, rows + 1):
        costs[row][0] = row
        moves[row][0] = "删除"
    for column in range(1, columns + 1):
        costs[0][column] = column
        moves[0][column] = "插入"

    for row in range(1, rows + 1):
        for column in range(1, columns + 1):
            substitution = costs[row - 1][column - 1] + _pair_cost(
                expected[row - 1], spoken[column - 1]
            )
            deletion = costs[row - 1][column] + 1
            insertion = costs[row][column - 1] + 1

            best = min(substitution, deletion, insertion)
            costs[row][column] = best
            if substitution == best:
                moves[row][column] = "对齐"
            elif deletion == best:
                moves[row][column] = "删除"
            else:
                moves[row][column] = "插入"

    alignment: list[tuple[str, Step | None, _ReadbackEntry | None]] = []
    row, column = rows, columns
    while row > 0 or column > 0:
        move = moves[row][column]
        if row > 0 and column > 0 and move == "对齐":
            alignment.append(("对齐", expected[row - 1], spoken[column - 1]))
            row -= 1
            column -= 1
        elif row > 0 and (column == 0 or move == "删除"):
            alignment.append(("缺失", expected[row - 1], None))
            row -= 1
        else:
            alignment.append(("多余", None, spoken[column - 1]))
            column -= 1

    alignment.reverse()
    matched = sum(
        1
        for kind, step, entry in alignment
        if kind == "对齐"
        and step is not None
        and entry is not None
        and step.device == entry.device
        and step.action == entry.action
    )
    return alignment, matched


def _operation_text(device: str, action: str) -> str:
    if action and device:
        return f"{action}{device}"
    return action or device or "未识别"


def verify_readback(
    ticket: Ticket, readback_text: str
) -> list[ReadbackIssue]:
    """对唱票复诵文本进行顺序对齐和逐项校核。"""
    alignment, _ = _align_readback(ticket, readback_text)
    issues: list[ReadbackIssue] = []
    expected_index = 0
    spoken_index = 0

    for kind, step, entry in alignment:
        if kind != "多余":
            expected_index += 1
        if kind != "缺失":
            spoken_index += 1

        if kind == "缺失" and step is not None:
            expected_text = _operation_text(step.device, step.action)
            issues.append(
                ReadbackIssue(
                    "MISSING_STEP",
                    expected_index,
                    expected_text,
                    "",
                    f"第{expected_index}项复诵缺失，应为“{expected_text}”。",
                )
            )
            continue

        if kind == "多余" and entry is not None:
            got_text = _operation_text(entry.device, entry.action)
            issues.append(
                ReadbackIssue(
                    "EXTRA_STEP",
                    spoken_index,
                    "",
                    got_text,
                    f"复诵中存在多余的第{spoken_index}项“{got_text}”。",
                )
            )
            continue

        if step is None or entry is None:
            continue

        expected_text = _operation_text(step.device, step.action)
        got_text = _operation_text(entry.device, entry.action)

        if step.device != entry.device:
            issues.append(
                ReadbackIssue(
                    "MISMATCH_DEVICE",
                    expected_index,
                    expected_text,
                    got_text,
                    f"第{expected_index}项设备不一致："
                    f"应为“{step.device or '未识别'}”，"
                    f"复诵为“{entry.device or '未识别'}”。",
                )
            )

        if step.action != entry.action:
            issues.append(
                ReadbackIssue(
                    "MISMATCH_ACTION",
                    expected_index,
                    expected_text,
                    got_text,
                    f"第{expected_index}项动作不一致："
                    f"应为“{step.action or '未识别'}”，"
                    f"复诵为“{entry.action or '未识别'}”。",
                )
            )

    return issues

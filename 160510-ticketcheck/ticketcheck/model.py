"""数据模型：操作票、步骤与校核结果。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Step:
    seq: int
    text: str
    device: str
    action: str


@dataclass
class Ticket:
    ticket_id: str
    task: str
    devices: list[str]
    steps: list[Step]


@dataclass
class Violation:
    code: str
    seq: int
    message: str


@dataclass
class ReadbackIssue:
    code: str
    index: int
    expected: str
    got: str
    message: str


@dataclass
class _ReadbackEntry:
    text: str
    device: str
    action: str

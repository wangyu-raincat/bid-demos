"""安全规则校核：操作顺序规则与安全措施完整性。"""

from __future__ import annotations

import re

from .model import Step, Ticket, Violation
from .parser import DEVICE_SUFFIXES


def _digits(device: str) -> str:
    match = re.search(r"\d+", device)
    return match.group(0) if match else ""


def _device_type(device: str) -> str:
    for suffix in DEVICE_SUFFIXES:
        if device.endswith(suffix):
            return suffix
    return ""


def check_ticket(ticket: Ticket) -> list[Violation]:
    """按照内置安全规则校核操作票。"""
    violations: list[Violation] = []
    completed: list[Step] = []
    seen_operations: set[tuple[str, str]] = set()

    for step in ticket.steps:
        device = step.device
        action = step.action
        digits = _digits(device)
        device_type = _device_type(device)

        if device and device not in ticket.devices:
            violations.append(
                Violation(
                    "R5_UNKNOWN_DEVICE",
                    step.seq,
                    f"步骤{step.seq}使用的设备“{device}”不在设备清单中。",
                )
            )

        if device and action:
            operation = (device, action)
            if operation in seen_operations:
                violations.append(
                    Violation(
                        "R3_DUPLICATE",
                        step.seq,
                        f"步骤{step.seq}重复执行“{action}{device}”。",
                    )
                )
            else:
                seen_operations.add(operation)

        if action == "拉开" and device_type == "隔离开关" and len(digits) >= 2:
            breaker_digits = digits[:-1]
            paired_breakers = [
                item
                for item in ticket.devices
                if _device_type(item) == "断路器"
                and _digits(item) == breaker_digits
            ]
            if paired_breakers:
                breaker_opened = any(
                    previous.action == "拉开"
                    and previous.device in paired_breakers
                    for previous in completed
                )
                if not breaker_opened:
                    violations.append(
                        Violation(
                            "R1_ORDER_OPEN",
                            step.seq,
                            f"步骤{step.seq}拉开隔离开关“{device}”前，"
                            f"未先拉开对应断路器“{paired_breakers[0]}”。",
                        )
                    )

        if action == "合上" and device_type == "断路器" and digits:
            paired_isolators = [
                item
                for item in ticket.devices
                if _device_type(item) == "隔离开关"
                and len(_digits(item)) >= 2
                and _digits(item)[:-1] == digits
            ]
            if paired_isolators:
                isolator_closed = any(
                    previous.action == "合上"
                    and previous.device in paired_isolators
                    for previous in completed
                )
                if not isolator_closed:
                    violations.append(
                        Violation(
                            "R1_ORDER_CLOSE",
                            step.seq,
                            f"步骤{step.seq}合上断路器“{device}”前，"
                            "未先合上对应隔离开关。",
                        )
                    )

        is_grounding = (
            action == "装设接地线"
            or (action == "合上" and device_type == "接地刀闸")
        )
        if is_grounding:
            verified = False
            for previous in completed:
                if previous.action != "验电" or not previous.device:
                    continue
                previous_digits = _digits(previous.device)
                same_device = previous.device == device
                same_family = (
                    bool(digits)
                    and bool(previous_digits)
                    and digits[:3] == previous_digits[:3]
                )
                if same_device or same_family:
                    verified = True
                    break

            if not verified:
                violations.append(
                    Violation(
                        "R2_GROUND_NO_VERIFY",
                        step.seq,
                        f"步骤{step.seq}执行接地操作“{step.text}”前，"
                        "未在同一设备或设备族上验电。",
                    )
                )

        completed.append(step)

    has_open_action = any(step.action == "拉开" for step in ticket.steps)
    if has_open_action:
        permit_step = next(
            (step for step in ticket.steps if step.text == "许可开工"),
            None,
        )
        boundary_seq = permit_step.seq if permit_step else 0
        relevant_steps = []
        for step in ticket.steps:
            if permit_step is not None and step.seq >= permit_step.seq:
                break
            relevant_steps.append(step)

        has_verify = any(step.action == "验电" for step in relevant_steps)
        has_grounding = any(
            step.action == "装设接地线"
            or (
                step.action == "合上"
                and _device_type(step.device) == "接地刀闸"
            )
            for step in relevant_steps
        )

        missing: list[str] = []
        if not has_verify:
            missing.append("验电")
        if not has_grounding:
            missing.append("接地措施")

        if missing:
            location = (
                f"许可开工步骤{boundary_seq}前"
                if permit_step is not None
                else "操作票结束前"
            )
            violations.append(
                Violation(
                    "R4_MISSING_SAFETY",
                    boundary_seq,
                    f"{location}缺少安全措施：{'、'.join(missing)}。",
                )
            )

    return sorted(violations, key=lambda item: (item.seq, item.code))

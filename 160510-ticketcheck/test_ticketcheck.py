import unittest
from pathlib import Path

from ticketcheck import check_ticket, parse_ticket, verify_readback


BASE_DIR = Path(__file__).resolve().parent
SAMPLES_DIR = BASE_DIR / "samples"


def load_sample(name: str) -> str:
    return (SAMPLES_DIR / name).read_text(encoding="utf-8")


class TicketCheckTests(unittest.TestCase):
    def test_parser_extracts_devices_and_actions(self):
        ticket = parse_ticket(load_sample("ticket_ok.txt"))

        self.assertEqual(ticket.ticket_id, "2026-001")
        self.assertEqual(ticket.task, "101间隔停电检修")
        self.assertEqual(
            ticket.devices,
            ["101断路器", "1011隔离开关", "1013接地刀闸"],
        )
        self.assertEqual(len(ticket.steps), 7)

        extracted = [
            (step.device, step.action)
            for step in ticket.steps
        ]
        self.assertEqual(
            extracted,
            [
                ("101断路器", "拉开"),
                ("1011隔离开关", "拉开"),
                ("101断路器", "检查"),
                ("1013接地刀闸", "验电"),
                ("1013接地刀闸", "合上"),
                ("1013接地刀闸", "挂牌"),
                ("", ""),
            ],
        )

    def test_ticket_ok_has_no_violations(self):
        ticket = parse_ticket(load_sample("ticket_ok.txt"))
        self.assertEqual(check_ticket(ticket), [])

    def test_ticket_bad_has_exact_expected_codes(self):
        ticket = parse_ticket(load_sample("ticket_bad.txt"))
        codes = {violation.code for violation in check_ticket(ticket)}

        # 本样例同时触发R4：许可开工前存在接地措施，但缺少验电。
        self.assertEqual(
            codes,
            {
                "R1_ORDER_OPEN",
                "R2_GROUND_NO_VERIFY",
                "R3_DUPLICATE",
                "R4_MISSING_SAFETY",
                "R5_UNKNOWN_DEVICE",
            },
        )

    def test_bad_readback_has_device_mismatch_and_missing_step(self):
        ticket = parse_ticket(load_sample("ticket_ok.txt"))
        issues = verify_readback(ticket, load_sample("readback_bad.txt"))

        self.assertEqual(
            {issue.code for issue in issues},
            {"MISMATCH_DEVICE", "MISSING_STEP"},
        )
        self.assertEqual(len(issues), 2)

    def test_perfect_readback_has_no_issues(self):
        ticket = parse_ticket(load_sample("ticket_ok.txt"))
        perfect_readback = "\n".join(
            [
                "复诵：拉开101断路器",
                "复诵：拉开1011隔离开关",
                "复诵：检查101断路器",
                "复诵：验电1013接地刀闸",
                "复诵：合上1013接地刀闸",
                "复诵：挂牌1013接地刀闸",
            ]
        )

        self.assertEqual(verify_readback(ticket, perfect_readback), [])


if __name__ == "__main__":
    unittest.main()

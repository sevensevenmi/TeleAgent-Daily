import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import teleagent_daily


class FakeResponse:
    def __init__(self, payload=None, *, status_code=200, text=None):
        self.status_code = status_code
        self.payload = payload
        self.text = (
            text
            if text is not None
            else json.dumps(payload, ensure_ascii=False) if payload is not None else ""
        )

    def json(self):
        return self.payload


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []
        self.closed = False

    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        if not self.responses:
            return FakeResponse({"message": "not found"}, status_code=404)
        return self.responses.pop(0)

    def close(self):
        self.closed = True


class SessionFactory:
    def __init__(self, groups):
        self.groups = [list(group) for group in groups]
        self.sessions = []

    def __call__(self):
        session = FakeSession(self.groups.pop(0))
        self.sessions.append(session)
        return session


def status(claimed=False, visible=True, claimable=100, total_days=2, total_points=300):
    return FakeResponse(
        {
            "code": 0,
            "data": {
                "daily_task": {
                    "visible": visible,
                    "daily_claimable_points": claimable,
                    "claimed_today": claimed,
                    "total_claim_days": total_days,
                    "total_claimed_points": total_points,
                    "button_text": "领取",
                }
            },
        }
    )


def points(balance):
    return FakeResponse(
        {"code": 0, "data": {"pointsBalance": balance}}
    )


def account():
    return teleagent_daily.load_accounts(
        {
            "TELEAGENT_USER_ID": "user-123",
            "TELEAGENT_OPERATION_TOKEN": "operation-secret",
            "TELEAGENT_OPER_TOKEN": "oper-secret",
        }
    )[0]


class TeleAgentDailyTests(unittest.TestCase):
    def test_load_multi_account_and_single_env(self):
        accounts = teleagent_daily.load_accounts(
            {
                "TELEAGENT_ACCOUNTS": (
                    "13800138000|u1|op1|oper1\n"
                    "second|u2|op2|"
                )
            }
        )
        self.assertEqual(2, len(accounts))
        self.assertEqual("138****8000", accounts[0].note)
        self.assertEqual("second", accounts[1].note)
        self.assertEqual("", accounts[1].oper_token)

        single = teleagent_daily.load_accounts(
            {
                "TELEAGENT_USER_ID": "u3",
                "TELEAGENT_OPERATION_TOKEN": "op3",
            }
        )
        self.assertEqual("account_1", single[0].note)
        self.assertEqual("u3", single[0].user_id)

    def test_claim_requires_status_and_positive_balance_delta(self):
        factory = SessionFactory(
            [
                [
                    status(False, claimable=100),
                    points(1000),
                    FakeResponse({"code": 0, "data": True}),
                    status(True, claimable=0, total_days=3, total_points=400),
                    points(1100),
                ]
            ]
        )
        result = teleagent_daily.check_account(
            account(),
            base_url="https://example.test",
            session_factory=factory,
        )
        self.assertEqual("CLAIMED", result["result"])
        self.assertTrue(result["ok"])
        self.assertEqual(100, result["credit"])
        self.assertEqual(
            ["GET", "GET", "GET", "GET", "GET", "GET"],
            [call[0] for call in factory.sessions[0].calls],
        )
        claim_url = factory.sessions[0].calls[2][1]
        self.assertIn("type=daily_login", claim_url)
        headers = factory.sessions[0].calls[0][2]["headers"]
        self.assertEqual("operation-secret", headers["X-Token"])
        self.assertEqual("user-123", headers["userId"])
        self.assertIn("operToken=oper-secret", headers["Cookie"])
        self.assertIn("operationToken=operation-secret", headers["Cookie"])

    def test_already_claimed_skips_claim(self):
        factory = SessionFactory([[status(True), points(500)]])
        result = teleagent_daily.check_account(
            account(),
            base_url="https://example.test",
            session_factory=factory,
        )
        self.assertEqual("ALREADY_CLAIMED", result["result"])
        self.assertTrue(result["ok"])
        self.assertEqual(3, len(factory.sessions[0].calls))

    def test_query_mode_does_not_claim(self):
        factory = SessionFactory([[status(False), points(500)]])
        result = teleagent_daily.check_account(
            account(),
            mode="query",
            base_url="https://example.test",
            session_factory=factory,
        )
        self.assertEqual("AVAILABLE", result["result"])
        self.assertTrue(result["ok"])
        self.assertEqual(3, len(factory.sessions[0].calls))

    def test_hidden_task_is_inactive(self):
        factory = SessionFactory([[status(False, visible=False), points(500)]])
        result = teleagent_daily.check_account(
            account(),
            base_url="https://example.test",
            session_factory=factory,
        )
        self.assertEqual("INACTIVE", result["result"])
        self.assertFalse(result["ok"])

    def test_status_not_applied_is_failure(self):
        factory = SessionFactory(
            [
                [
                    status(False),
                    points(1000),
                    FakeResponse({"code": 0}),
                    status(False),
                    points(1000),
                ]
            ]
        )
        result = teleagent_daily.check_account(
            account(),
            base_url="https://example.test",
            session_factory=factory,
        )
        self.assertEqual("CLAIM_NOT_APPLIED", result["result"])
        self.assertFalse(result["ok"])

    def test_claimed_but_balance_not_increased_is_failure(self):
        factory = SessionFactory(
            [
                [
                    status(False, claimable=100),
                    points(1000),
                    FakeResponse({"code": 0}),
                    status(True, claimable=0),
                    points(1000),
                ]
            ]
        )
        result = teleagent_daily.check_account(
            account(),
            base_url="https://example.test",
            session_factory=factory,
        )
        self.assertEqual("CREDIT_UNCONFIRMED", result["result"])
        self.assertFalse(result["ok"])

    def test_401_is_auth_expired(self):
        factory = SessionFactory(
            [[FakeResponse({"message": "unauthorized"}, status_code=401)]]
        )
        result = teleagent_daily.check_account(
            account(),
            base_url="https://example.test",
            session_factory=factory,
        )
        self.assertEqual("AUTH_EXPIRED", result["result"])

    def test_api_error_redacts_tokens(self):
        factory = SessionFactory(
            [
                [
                    FakeResponse(
                        {
                            "code": 500,
                            "message": "bad operation-secret and oper-secret",
                        }
                    )
                ]
            ]
        )
        result = teleagent_daily.check_account(
            account(),
            base_url="https://example.test",
            session_factory=factory,
        )
        rendered = json.dumps(result, ensure_ascii=False)
        self.assertEqual("BUSINESS_ERROR", result["result"])
        self.assertNotIn("operation-secret", rendered)
        self.assertNotIn("oper-secret", rendered)
        self.assertIn("[REDACTED]", rendered)

    def test_multi_account_isolation(self):
        accounts = teleagent_daily.load_accounts(
            {
                "TELEAGENT_ACCOUNTS": (
                    "one|u1|op1|oper1\n"
                    "two|u2|op2|oper2"
                )
            }
        )
        factory = SessionFactory(
            [
                [status(True), points(100)],
                [FakeResponse({"message": "expired"}, status_code=403)],
            ]
        )
        results = teleagent_daily.run_accounts(
            accounts,
            base_url="https://example.test",
            session_factory=factory,
            output=lambda _: None,
        )
        self.assertEqual("ALREADY_CLAIMED", results[0]["result"])
        self.assertEqual("AUTH_EXPIRED", results[1]["result"])
        self.assertIsNot(factory.sessions[0], factory.sessions[1])
        self.assertTrue(all(session.closed for session in factory.sessions))

    def test_config_error_summary(self):
        output = []
        code = teleagent_daily.main(
            [],
            env={},
            session_factory=SessionFactory([]),
            output=output.append,
        )
        self.assertEqual(2, code)
        self.assertEqual("CONFIG_ERROR", output[0]["result"])
        self.assertEqual("teleagent", output[-1]["provider"])


if __name__ == "__main__":
    unittest.main()


class TeleAgentWelfareTests(unittest.TestCase):
    def test_parse_welfare_and_claim_url(self):
        payload = {
            "code": 0,
            "data": {
                "activity_data": [
                    {"activity_id": "checkin", "name": "连续签到礼", "visible": True, "action_type": "api", "action_status": "incomplete", "jump_url": "/superCowork/sapi/api/v1/onboarding/claim"},
                    {"activity_id": "web", "name": "活动页", "visible": True, "action_type": "web", "action_status": "incomplete", "jump_url": "https://example.com/x"},
                    {"activity_id": "hidden", "name": "隐藏", "visible": False, "action_type": "api", "action_status": "incomplete", "jump_url": "/x"},
                    {"activity_id": "done", "name": "已完成", "visible": True, "action_type": "api", "action_status": "completed"},
                ]
            },
        }
        activities = teleagent_daily.parse_welfare_activities(payload)
        self.assertEqual(3, len(activities))
        claimable = teleagent_daily.claimable_welfare(activities)
        self.assertEqual(["连续签到礼"], [teleagent_daily.welfare_activity_name(a) for a in claimable])
        self.assertEqual(
            "https://agent.teleai.com.cn/superCowork/sapi/api/v1/onboarding/claim",
            teleagent_daily.welfare_claim_url(claimable[0]["jump_url"]),
        )
        self.assertEqual("https://example.com/x", teleagent_daily.welfare_claim_url("https://example.com/x"))
        self.assertEqual("", teleagent_daily.welfare_claim_url(""))

    def test_check_account_claims_welfare_api_activity(self):
        factory = SessionFactory(
            [
                [
                    status(True),
                    points(500),
                    FakeResponse(
                        {
                            "code": 0,
                            "data": {
                                "activity_data": [
                                    {
                                        "activity_id": "checkin",
                                        "name": "连续签到礼",
                                        "visible": True,
                                        "action_type": "api",
                                        "action_status": "incomplete",
                                        "jump_url": "/superCowork/sapi/api/v1/onboarding/claim",
                                    },
                                    {
                                        "activity_id": "web",
                                        "name": "活动页",
                                        "visible": True,
                                        "action_type": "web",
                                        "action_status": "incomplete",
                                        "jump_url": "https://example.com/x",
                                    },
                                ]
                            },
                        }
                    ),
                    FakeResponse({"code": 0, "data": {"ok": True}}),
                    FakeResponse(
                        {
                            "code": 0,
                            "data": {
                                "activity_data": [
                                    {
                                        "activity_id": "checkin",
                                        "name": "连续签到礼",
                                        "visible": True,
                                        "action_type": "api",
                                        "action_status": "completed",
                                    },
                                    {
                                        "activity_id": "web",
                                        "name": "活动页",
                                        "visible": True,
                                        "action_type": "web",
                                        "action_status": "incomplete",
                                    },
                                ]
                            },
                        }
                    ),
                    FakeResponse(
                        {"code": 0, "data": [{"task_code": "first_login", "status": "claimed"}]}
                    ),
                ]
            ]
        )
        result = teleagent_daily.check_account(
            account(),
            base_url="https://example.test",
            session_factory=factory,
        )
        self.assertEqual("ALREADY_CLAIMED", result["result"])
        self.assertTrue(result["ok"])
        self.assertEqual(["连续签到礼"], result["welfare"]["claimed"])
        self.assertEqual(["first_login:claimed"], result["welfare"]["legacy"])
        self.assertTrue(any("活动页" in item for item in result["welfare"]["pending"]))
        self.assertIn("福利社领取：连续签到礼", result["message"])
        urls = [call[1] for call in factory.sessions[0].calls]
        self.assertIn("https://agent.teleai.com.cn/superCowork/sapi/api/v1/onboarding/claim", urls)


if __name__ == "__main__":
    unittest.main()

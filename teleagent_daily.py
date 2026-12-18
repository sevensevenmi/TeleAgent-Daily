#!/usr/bin/env python3
"""TeleAgent daily login reward with server-side status and points readback."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass
from typing import Any, Callable, Mapping, Optional, Sequence

import requests


PROVIDER = "teleagent"
DEFAULT_BASE_URL = "https://agent.teleai.com.cn/meter/super-agent/user/portal"
BASE_URL_ENV = "TELEAGENT_BASE_URL"
ACCOUNTS_ENV = "TELEAGENT_ACCOUNTS"
USER_ID_ENV = "TELEAGENT_USER_ID"
OPERATION_TOKEN_ENV = "TELEAGENT_OPERATION_TOKEN"
OPER_TOKEN_ENV = "TELEAGENT_OPER_TOKEN"

STATUS_PATH = "/companyStore/v2/checkDayTask"
CLAIM_PATH = "/companyStore/checkTask"
POINTS_PATH = "/points/detail"
# 积分福利社活动列表（v3）：activity_data[] 每项带 action_type / jump_url / action_status。
# action_type=api 的活动由客户端直接 GET jump_url（去掉 /superCowork/sapi 前缀）领取。
WELFARE_PATH = "/companyStore/v3/checkDayTask?theme=light"
TASK_LIST_PATH = "/companyStore/checkTask"
WELFARE_CLAIMABLE = frozenset(("incomplete", "not_joined", "fixed"))
WELFARE_DONE = frozenset(("completed", "done", "claimed", "expired", "ended"))
GATEWAY_BASE = "https://agent.teleai.com.cn/superCowork/sapi"
REQUEST_TIMEOUT = 20
USER_AGENT = "Mozilla/5.0 TeleAgent"


class ConfigError(ValueError):
    """Configuration or credential input error."""


class APIError(RuntimeError):
    """Classified API failure."""

    def __init__(
        self,
        result: str,
        message: str,
        *,
        http_status: Optional[int] = None,
    ) -> None:
        super().__init__(message)
        self.result = result
        self.message = message
        self.http_status = http_status


@dataclass(frozen=True)
class Account:
    note: str
    user_id: str
    operation_token: str
    oper_token: str


def emit(payload: Mapping[str, Any]) -> None:
    print(
        json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str),
        flush=True,
    )


def _safe_label(raw: str, index: int) -> str:
    text = re.sub(r"[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]", " ", raw)
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return "account_%d" % index
    if re.fullmatch(r"1\d{10}", text):
        return text[:3] + "****" + text[-4:]
    if re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", text):
        local, domain = text.split("@", 1)
        return (local[:1] or "*") + "***@" + domain
    return text[:64]


def _redact(value: Any, secrets: Sequence[str]) -> str:
    text = str(value)
    unique: list[str] = []
    for secret in secrets:
        secret = str(secret or "")
        if secret and secret not in unique:
            unique.append(secret)
    for secret in sorted(unique, key=len, reverse=True):
        text = text.replace(secret, "[REDACTED]")
    return text


def load_accounts(
    env: Optional[Mapping[str, str]] = None,
) -> list[Account]:
    values = os.environ if env is None else env
    raw = str(values.get(ACCOUNTS_ENV, "") or "").strip()
    accounts: list[Account] = []

    if raw:
        lines = [line.strip() for line in re.split(r"[\r\n]+", raw) if line.strip()]
        for index, line in enumerate(lines, 1):
            parts = [part.strip() for part in line.split("|")]
            if len(parts) < 3 or len(parts) > 4:
                raise ConfigError(
                    "account %d must use label|userId|operationToken|operToken"
                    % index
                )
            label = parts[0]
            user_id = parts[1]
            operation_token = parts[2]
            oper_token = parts[3] if len(parts) == 4 else ""
            if not user_id or not operation_token:
                raise ConfigError("account %d has an empty required field" % index)
            accounts.append(
                Account(
                    note=_safe_label(label, index),
                    user_id=user_id,
                    operation_token=operation_token,
                    oper_token=oper_token,
                )
            )
        return accounts

    user_id = str(values.get(USER_ID_ENV, "") or "").strip()
    operation_token = str(values.get(OPERATION_TOKEN_ENV, "") or "").strip()
    oper_token = str(values.get(OPER_TOKEN_ENV, "") or "").strip()
    if not user_id and not operation_token:
        raise ConfigError(
            "TELEAGENT_ACCOUNTS or TELEAGENT_USER_ID + "
            "TELEAGENT_OPERATION_TOKEN is not configured"
        )
    if not user_id or not operation_token:
        raise ConfigError(
            "TELEAGENT_USER_ID and TELEAGENT_OPERATION_TOKEN must both be set"
        )
    return [
        Account(
            note="account_1",
            user_id=user_id,
            operation_token=operation_token,
            oper_token=oper_token,
        )
    ]


def resolve_base_url(env: Optional[Mapping[str, str]] = None) -> str:
    values = os.environ if env is None else env
    text = str(values.get(BASE_URL_ENV, DEFAULT_BASE_URL) or "").strip().rstrip("/")
    if not text.startswith("https://") and not text.startswith("http://"):
        raise ConfigError("TELEAGENT_BASE_URL must be an http(s) URL")
    return text


def make_session() -> requests.Session:
    session = requests.Session()
    session.headers.update(
        {
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
            "Referer": "https://agent.teleai.com.cn/teleagent-space",
        }
    )
    return session


def _headers(account: Account) -> dict[str, str]:
    headers = {
        "Accept": "application/json",
        "User-Agent": USER_AGENT,
        "Referer": "https://agent.teleai.com.cn/teleagent-space",
        "X-Token": account.operation_token,
        "userId": account.user_id,
    }
    cookies: list[str] = []
    if account.oper_token:
        cookies.append("operToken=" + account.oper_token)
    cookies.append("operationToken=" + account.operation_token)
    headers["Cookie"] = "; ".join(cookies)
    return headers


def _response_text(response: Any) -> str:
    text = getattr(response, "text", "")
    if text:
        return str(text)
    try:
        return json.dumps(response.json(), ensure_ascii=False)
    except Exception:
        return ""


def _payload_message(payload: Any) -> str:
    if not isinstance(payload, Mapping):
        return ""
    for key in ("message", "msg", "error", "detail", "errorMessage"):
        value = payload.get(key)
        if isinstance(value, Mapping):
            nested = _payload_message(value)
            if nested:
                return nested
        elif value not in (None, "", False):
            return str(value)
    data = payload.get("data")
    if isinstance(data, Mapping):
        return _payload_message(data)
    return ""


def _business_error(payload: Any) -> str:
    if not isinstance(payload, Mapping):
        return ""
    if payload.get("success") is False:
        return _payload_message(payload) or "request failed"
    code = payload.get("code")
    if code is not None:
        try:
            numeric = int(code)
        except (TypeError, ValueError):
            numeric = None
        if numeric not in (None, 0):
            return _payload_message(payload) or "business code %s" % code
    error = payload.get("error")
    if error not in (None, "", False, {}, []):
        return _payload_message(payload) or str(error)
    return ""


def _request_json(
    session: requests.Session,
    method: str,
    url: str,
    *,
    headers: Mapping[str, str],
    secrets: Sequence[str],
) -> tuple[Any, int]:
    try:
        response = session.request(
            method,
            url,
            headers=dict(headers),
            timeout=REQUEST_TIMEOUT,
            allow_redirects=False,
        )
    except requests.RequestException as exc:
        raise APIError(
            "NETWORK_ERROR",
            "network request failed: %s" % _redact(exc, secrets),
        ) from exc

    status = int(getattr(response, "status_code", 0) or 0)
    text = _response_text(response)
    if 300 <= status < 400:
        raise APIError(
            "AUTH_EXPIRED",
            "login session expired (HTTP %d redirect)" % status,
            http_status=status,
        )
    if status in (401, 403):
        raise APIError(
            "AUTH_EXPIRED",
            "login session is invalid or expired (HTTP %d)" % status,
            http_status=status,
        )
    if status == 429:
        raise APIError(
            "RATE_LIMITED",
            "request was rate limited (HTTP %d)" % status,
            http_status=status,
        )
    if not 200 <= status < 300:
        raise APIError(
            "HTTP_ERROR",
            "request failed (HTTP %d)" % status,
            http_status=status,
        )
    if "text/html" in text[:500].lower() or "<html" in text[:500].lower():
        raise APIError(
            "AUTH_EXPIRED",
            "login session expired; server returned a login page",
            http_status=status,
        )
    try:
        payload = response.json()
    except Exception as exc:
        raise APIError(
            "INVALID_JSON",
            "response is not JSON: %s" % _redact(exc, secrets),
            http_status=status,
        ) from exc
    if not isinstance(payload, Mapping):
        raise APIError(
            "INVALID_RESPONSE",
            "response is not a JSON object",
            http_status=status,
        )
    business = _business_error(payload)
    if business:
        if re.search(r"login|token|登录|过期|unauthorized", business, re.IGNORECASE):
            raise APIError(
                "AUTH_EXPIRED",
                _redact(business, secrets),
                http_status=status,
            )
        raise APIError(
            "BUSINESS_ERROR",
            _redact(business, secrets),
            http_status=status,
        )
    return payload, status


def _number(value: Any) -> Optional[float]:
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if number != number or number in (float("inf"), float("-inf")):
        return None
    return int(number) if number.is_integer() else number


def parse_status(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, Mapping):
        raise APIError("STATUS_UNRECOGNIZED", "status payload is missing")
    data = payload.get("data")
    if not isinstance(data, Mapping):
        raise APIError("STATUS_UNRECOGNIZED", "status payload has no data object")
    task = data.get("daily_task")
    if not isinstance(task, Mapping):
        raise APIError("STATUS_UNRECOGNIZED", "status payload has no daily_task")
    claimed = task.get("claimed_today")
    if not isinstance(claimed, bool):
        raise APIError(
            "STATUS_UNRECOGNIZED",
            "daily_task.claimed_today is not boolean",
        )
    return {
        "visible": task.get("visible") is True,
        "claimable_points": _number(task.get("daily_claimable_points")) or 0,
        "claimed_today": claimed,
        "total_days": _number(task.get("total_claim_days")),
        "total_points": _number(task.get("total_claimed_points")),
        "button_text": task.get("button_text"),
    }


def parse_points(payload: Any) -> Optional[float]:
    if not isinstance(payload, Mapping):
        return None
    data = payload.get("data")
    if not isinstance(data, Mapping):
        return None
    return _number(data.get("pointsBalance"))


def parse_welfare_activities(payload: Any) -> list[dict[str, Any]]:
    if not isinstance(payload, Mapping):
        return []
    data = payload.get("data")
    if not isinstance(data, Mapping):
        return []
    items: Any = None
    for key in ("activity_data", "activities", "list"):
        if isinstance(data.get(key), list):
            items = data.get(key)
            break
    if not isinstance(items, list):
        return []
    return [item for item in items if isinstance(item, Mapping) and item.get("visible") is not False]


def welfare_activity_name(activity: Mapping[str, Any]) -> str:
    for key in ("name", "title", "activity_name", "activity_id", "id"):
        value = activity.get(key)
        if value not in (None, ""):
            return str(value)
    return "?"


def claimable_welfare(activities: Sequence[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    return [
        activity
        for activity in activities
        if str(activity.get("action_type") or "") == "api"
        and str(activity.get("jump_url") or "").strip()
        and str(activity.get("action_status") or "") in WELFARE_CLAIMABLE
    ]


def welfare_claim_url(jump_url: Any) -> str:
    """对齐网页端：jump_url 去掉 /superCowork/sapi 后拼回网关根。"""
    raw = str(jump_url or "").strip()
    if not raw:
        return ""
    stripped = raw.replace("/superCowork/sapi", "")
    if re.match(r"^https?://", stripped):
        return stripped
    if stripped.startswith("/"):
        return GATEWAY_BASE + stripped
    return ""


def run_welfare_tasks(
    session: requests.Session,
    base_url: str,
    account: Account,
    secrets: Sequence[str],
    *,
    query_only: bool = False,
) -> dict[str, Any]:
    """福利社活动：读取 v3 列表，领取可领取的 api 活动并回读确认（best-effort）。"""
    summary: dict[str, Any] = {
        "total": 0,
        "claimed": [],
        "pending": [],
        "errors": [],
        "legacy": [],
    }
    try:
        payload, _ = _request_json(
            session,
            "GET",
            base_url + WELFARE_PATH,
            headers=_headers(account),
            secrets=secrets,
        )
    except APIError as exc:
        if exc.http_status not in (404, 405):
            summary["errors"].append("welfare list: %s" % _redact(exc.message, secrets))
        return summary

    activities = parse_welfare_activities(payload)
    summary["total"] = len(activities)
    claimed_names: list[str] = []
    if not query_only:
        for activity in claimable_welfare(activities):
            name = welfare_activity_name(activity)
            url = welfare_claim_url(activity.get("jump_url"))
            if not url:
                summary["errors"].append("%s: invalid jump_url" % name)
                continue
            try:
                _request_json(
                    session,
                    "GET",
                    url,
                    headers=_headers(account),
                    secrets=secrets,
                )
                summary["claimed"].append(name)
                claimed_names.append(name)
            except APIError as exc:
                summary["errors"].append("%s: %s" % (name, _redact(exc.message, secrets)))

    for activity in activities:
        name = welfare_activity_name(activity)
        status = str(activity.get("action_status") or "")
        if (
            str(activity.get("action_type") or "") == "api"
            and status in WELFARE_CLAIMABLE
            and name not in claimed_names
        ):
            continue
        if status not in WELFARE_DONE:
            summary["pending"].append(
                "%s(%s/%s)" % (name, activity.get("action_type") or "?", status or "?")
            )

    if claimed_names:
        try:
            again, _ = _request_json(
                session,
                "GET",
                base_url + WELFARE_PATH,
                headers=_headers(account),
                secrets=secrets,
            )
            by_name = {welfare_activity_name(a): a for a in parse_welfare_activities(again)}
            for name in claimed_names:
                current = by_name.get(name)
                if current and str(current.get("action_status") or "") in WELFARE_CLAIMABLE:
                    summary["errors"].append("%s: status unchanged after claim" % name)
        except APIError as exc:
            summary["errors"].append("welfare readback: %s" % _redact(exc.message, secrets))

    try:
        legacy_payload, _ = _request_json(
            session,
            "GET",
            base_url + TASK_LIST_PATH,
            headers=_headers(account),
            secrets=secrets,
        )
        data = legacy_payload.get("data") if isinstance(legacy_payload, Mapping) else None
        items = data if isinstance(data, list) else data.get("list") if isinstance(data, Mapping) else None
        if isinstance(items, list):
            summary["legacy"] = [
                "%s:%s"
                % (
                    item.get("task_code") or "?",
                    item.get("status")
                    or item.get("task_status")
                    or ("claimed" if item.get("claimed") is True else "pending"),
                )
                for item in items
                if isinstance(item, Mapping)
            ]
    except APIError:
        pass
    return summary


def _attach_welfare(
    result: dict[str, Any],
    session: requests.Session,
    base_url: str,
    account: Account,
    secrets: Sequence[str],
    *,
    query_only: bool,
) -> dict[str, Any]:
    welfare = run_welfare_tasks(
        session,
        base_url,
        account,
        secrets,
        query_only=query_only,
    )
    result["welfare"] = welfare
    parts = [str(result.get("message") or "")]
    if welfare["claimed"]:
        parts.append("福利社领取：" + "、".join(welfare["claimed"]))
    if welfare["pending"]:
        parts.append("福利社待完成：" + "、".join(welfare["pending"]))
    if welfare["errors"]:
        parts.append("福利社：" + "；".join(welfare["errors"][:2]))
    result["message"] = "；".join(part for part in parts if part)[:600]
    return result


def _read_status(
    session: requests.Session,
    base_url: str,
    account: Account,
    secrets: Sequence[str],
) -> tuple[dict[str, Any], int]:
    payload, status = _request_json(
        session,
        "GET",
        base_url + STATUS_PATH,
        headers=_headers(account),
        secrets=secrets,
    )
    return parse_status(payload), status


def _read_points(
    session: requests.Session,
    base_url: str,
    account: Account,
    secrets: Sequence[str],
) -> tuple[Optional[float], Optional[int], Optional[str]]:
    try:
        payload, status = _request_json(
            session,
            "GET",
            base_url + POINTS_PATH,
            headers=_headers(account),
            secrets=secrets,
        )
        return parse_points(payload), status, None
    except APIError as exc:
        return None, exc.http_status, exc.message


def _result(
    account: Account,
    result: str,
    ok: bool,
    message: str,
    *,
    http_status: Optional[int] = None,
    before: Optional[Mapping[str, Any]] = None,
    after: Optional[Mapping[str, Any]] = None,
    points_before: Optional[float] = None,
    points_after: Optional[float] = None,
    credit: Optional[float] = None,
    points_error: Optional[str] = None,
) -> dict[str, Any]:
    before = before or {}
    after = after or {}
    payload = {
        "account": account.note,
        "provider": PROVIDER,
        "result": result,
        "ok": ok,
        "message": message,
        "http_status": http_status,
        "claimed": result in ("CLAIMED", "ALREADY_CLAIMED"),
        "before_claimed_today": before.get("claimed_today"),
        "after_claimed_today": after.get("claimed_today"),
        "claimable_points": (after or before).get("claimable_points"),
        "total_days": (after or before).get("total_days"),
        "total_points": (after or before).get("total_points"),
        "points_balance_before": points_before,
        "points_balance_after": points_after,
        "credit": credit,
    }
    if points_error:
        payload["points_error"] = points_error
    return payload


def check_account(
    account: Account,
    *,
    mode: str = "claim",
    base_url: Optional[str] = None,
    session_factory: Callable[[], requests.Session] = make_session,
) -> dict[str, Any]:
    try:
        resolved_base_url = (
            base_url.rstrip("/") if base_url else resolve_base_url()
        )
    except ConfigError as exc:
        return _result(account, "CONFIG_ERROR", False, str(exc))
    secrets = [account.user_id, account.operation_token, account.oper_token]
    session = None
    try:
        session = session_factory()
        before, before_status = _read_status(
            session,
            resolved_base_url,
            account,
            secrets,
        )
        points_before, _, points_error = _read_points(
            session,
            resolved_base_url,
            account,
            secrets,
        )
        if before["claimed_today"]:
            return _attach_welfare(
                _result(
                    account,
                    "ALREADY_CLAIMED",
                    True,
                    "today's daily login reward was already claimed",
                    http_status=before_status,
                    before=before,
                    after=before,
                    points_before=points_before,
                    points_after=points_before,
                    points_error=points_error,
                ),
                session,
                resolved_base_url,
                account,
                secrets,
                query_only=(mode == "query"),
            )
        if not before["visible"]:
            return _attach_welfare(
                _result(
                    account,
                    "INACTIVE",
                    False,
                    "daily login task is not visible for this account",
                    http_status=before_status,
                    before=before,
                    after=before,
                    points_before=points_before,
                    points_after=points_before,
                    points_error=points_error,
                ),
                session,
                resolved_base_url,
                account,
                secrets,
                query_only=(mode == "query"),
            )
        if mode == "query":
            return _attach_welfare(
                _result(
                    account,
                    "AVAILABLE",
                    True,
                    "today's daily login reward is available",
                    http_status=before_status,
                    before=before,
                    after=before,
                    points_before=points_before,
                    points_after=points_before,
                    points_error=points_error,
                ),
                session,
                resolved_base_url,
                account,
                secrets,
                query_only=True,
            )

        _, claim_status = _request_json(
            session,
            "GET",
            resolved_base_url + CLAIM_PATH + "?type=daily_login",
            headers=_headers(account),
            secrets=secrets,
        )
        after, after_status = _read_status(
            session,
            resolved_base_url,
            account,
            secrets,
        )
        points_after, _, points_error = _read_points(
            session,
            resolved_base_url,
            account,
            secrets,
        )
        if not after["claimed_today"]:
            return _attach_welfare(
                _result(
                    account,
                    "CLAIM_NOT_APPLIED",
                    False,
                    "claim request returned success but claimed_today is still false",
                    http_status=after_status or claim_status,
                    before=before,
                    after=after,
                    points_before=points_before,
                    points_after=points_after,
                    points_error=points_error,
                ),
                session,
                resolved_base_url,
                account,
                secrets,
                query_only=False,
            )

        expected = _number(before.get("claimable_points")) or 0
        delta = None
        if points_before is not None and points_after is not None:
            delta = points_after - points_before
            if isinstance(delta, float) and delta.is_integer():
                delta = int(delta)
        if expected > 0 and (delta is None or delta <= 0):
            return _attach_welfare(
                _result(
                    account,
                    "CREDIT_UNCONFIRMED",
                    False,
                    "claimed_today is true, but the points balance did not increase",
                    http_status=after_status or claim_status,
                    before=before,
                    after=after,
                    points_before=points_before,
                    points_after=points_after,
                    points_error=points_error,
                ),
                session,
                resolved_base_url,
                account,
                secrets,
                query_only=False,
            )
        return _attach_welfare(
            _result(
                account,
                "CLAIMED",
                True,
                "daily login confirmed by claimed_today and points readback",
                http_status=after_status or claim_status,
                before=before,
                after=after,
                points_before=points_before,
                points_after=points_after,
                credit=delta,
                points_error=points_error,
            ),
            session,
            resolved_base_url,
            account,
            secrets,
            query_only=False,
        )
    except APIError as exc:
        return _result(
            account,
            exc.result,
            False,
            exc.message,
            http_status=exc.http_status,
        )
    except ConfigError as exc:
        return _result(account, "CONFIG_ERROR", False, str(exc))
    except Exception as exc:
        return _result(
            account,
            "UNEXPECTED_ERROR",
            False,
            "unexpected error: %s" % _redact(exc, secrets),
        )
    finally:
        close = getattr(session, "close", None)
        if callable(close):
            close()


def run_accounts(
    accounts: Sequence[Account],
    *,
    mode: str = "claim",
    base_url: Optional[str] = None,
    session_factory: Callable[[], requests.Session] = make_session,
    output: Callable[[Mapping[str, Any]], None] = emit,
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for account in accounts:
        result = check_account(
            account,
            mode=mode,
            base_url=base_url,
            session_factory=session_factory,
        )
        results.append(result)
        output(result)
    return results


def build_summary(results: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    success = sum(1 for result in results if result.get("ok") is True)
    return {
        "provider": PROVIDER,
        "accounts": len(results),
        "success": success,
        "failed": len(results) - success,
        "claimed_now": sum(
            1 for result in results if result.get("result") == "CLAIMED"
        ),
        "already_claimed": sum(
            1 for result in results if result.get("result") == "ALREADY_CLAIMED"
        ),
        "results": [dict(result) for result in results],
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Claim the TeleAgent daily login reward."
    )
    parser.add_argument("--query", "--status", action="store_true", dest="query")
    parser.add_argument("--only", type=int, default=0)
    return parser


def main(
    argv: Optional[Sequence[str]] = None,
    *,
    env: Optional[Mapping[str, str]] = None,
    session_factory: Callable[[], requests.Session] = make_session,
    output: Callable[[Mapping[str, Any]], None] = emit,
) -> int:
    args = build_parser().parse_args(argv)
    mode = "query" if args.query else "claim"
    try:
        accounts = load_accounts(env)
        base_url = resolve_base_url(env)
        if args.only:
            if args.only < 1 or args.only > len(accounts):
                raise ConfigError("--only is outside the configured account range")
            accounts = [accounts[args.only - 1]]
    except ConfigError as exc:
        result = _result(
            Account("config", "", "", ""),
            "CONFIG_ERROR",
            False,
            str(exc),
        )
        summary = build_summary([result])
        output(result)
        output(summary)
        return 2

    results = run_accounts(
        accounts,
        mode=mode,
        base_url=base_url,
        session_factory=session_factory,
        output=output,
    )
    summary = build_summary(results)
    output(summary)
    return 0 if summary["failed"] == 0 else 1


def _configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8", errors="replace")


if __name__ == "__main__":
    _configure_utf8_stdio()
    sys.exit(main())

<div align="center">

# 🛰️ TeleAgent Daily

**TeleAgent daily login reward · multi-account · status → claim → status / points**

[简体中文](../README.md) · [English](README.en.md) · [繁體中文](README.zh-Hant.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Português (BR)](README.pt-BR.md)

</div>

> [!IMPORTANT]
> This project is free. Resale, paywalling, paid redeployment, author
> impersonation, and removal of copyright notices are prohibited. See
> [NOTICE.md](../NOTICE.md).

## What It Does

TeleAgent Daily checks the daily login task, claims it when available, and
confirms the result through a second task-status read and a points balance
comparison.

| Item | Description |
| :--- | :--- |
| Input | `TELEAGENT_ACCOUNTS` or the single-account environment variables |
| Output | Per-account JSON and a final aggregate JSON |
| Runtime | Python 3.9+ with `requests` |
| Deploy | Windows, Linux, Qinglong, GitHub Actions |
| Success | `claimed_today=true`, plus a positive balance delta when reward > 0 |

## Flow

```text
GET checkDayTask
  ├─ claimed_today=true  -> ALREADY_CLAIMED
  └─ claimed_today=false -> GET points/detail
                            -> GET checkTask?type=daily_login
                            -> GET checkDayTask
                            -> GET points/detail
```

HTTP 200 or a successful claim response alone is not success.

## Credentials

Multi-account format:

```text
label|userId|operationToken|operToken
```

`operToken` may be empty but the final separator remains.

Single-account variables:

| Variable | Required | Meaning |
| :--- | :---: | :--- |
| `TELEAGENT_USER_ID` | Yes | Portal `userId` header |
| `TELEAGENT_OPERATION_TOKEN` | Yes | `operationToken` Cookie and `X-Token` |
| `TELEAGENT_OPER_TOKEN` | No | `operToken` Cookie |

Never commit real userIds, Tokens, Cookies, reports, or screenshots.

## Local Run

```bash
python -m pip install -r requirements.txt
export TELEAGENT_USER_ID='v1_public_123456'
export TELEAGENT_OPERATION_TOKEN='<operationToken>'
export TELEAGENT_OPER_TOKEN='<operToken>'
python teleagent_daily.py
```

Status only:

```bash
python teleagent_daily.py --query
```

## Qinglong

1. Install `requests`.
2. Upload `teleagent_daily.py`.
3. Add `TELEAGENT_ACCOUNTS` or the three single-account variables.
4. Create a scheduled task with `task teleagent_daily.py`.
5. Run once per day at 08:17 Beijing time.

## GitHub Actions

The workflow tests on every push to `main`. The daily run claims the reward and
uploads a JSON report. Without credentials, the scheduled claim is skipped with
an explicit notice.

| Secret | Required | Value |
| :--- | :---: | :--- |
| `TELEAGENT_ACCOUNTS` | Either one | Multi-account credentials |
| `TELEAGENT_USER_ID` | Either one | Single-account userId |
| `TELEAGENT_OPERATION_TOKEN` | Either one | Single-account operationToken |
| `TELEAGENT_OPER_TOKEN` | No | Single-account operToken |

The cron is `17 0 * * *` UTC, 08:17 Beijing time.

## Success Criteria

- `ALREADY_CLAIMED`: `claimed_today=true` before the run.
- `CLAIMED`: `claimed_today=true` after the claim.
- A reward greater than zero also requires a positive points balance delta.
- `CLAIM_NOT_APPLIED`, `CREDIT_UNCONFIRMED`, and `INACTIVE` are failures.

## Test

```bash
python -m unittest discover -s tests -v
python -m compileall -q .
python -m ruff check teleagent_daily.py tests
```

Tests use fake sessions and never contact the live service.

## Privacy

No credentials or personal data are stored in this repository. Reports, Cookie
files, authentication files, and logs are ignored by Git.

## Disclaimer

Use this project for lawful personal automation. Activity rules, interfaces,
eligibility, and balances are controlled by the service provider.

---

[Chinese README](../README.md) · [Usage policy](../NOTICE.md) · [Donation and Star History](../README.md#star-trail)

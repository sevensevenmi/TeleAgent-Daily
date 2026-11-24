<div align="center">

# 🛰️ TeleAgent Daily

**TeleAgent 일일 로그인 보상 · 다중 계정 · status → claim → status / points**

[简体中文](../README.md) · [English](README.en.md) · [繁體中文](README.zh-Hant.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Português (BR)](README.pt-BR.md)

</div>

> [!IMPORTANT]
> 이 프로젝트는 무료입니다. 재판매, 유료 패키징, 유료 대행 배포, 작성자 사칭, 저작권 표시 제거를 금지합니다. 자세한 내용은 [NOTICE.md](../NOTICE.md)를 확인하세요.

## 기능

TeleAgent Daily는 일일 로그인 작업을 확인하고, 받을 수 있을 때만 claim을 보낸 뒤 작업 상태와 포인트 잔액을 다시 읽습니다.

| 항목 | 설명 |
| :--- | :--- |
| 입력 | `TELEAGENT_ACCOUNTS` 또는 단일 계정 환경 변수 |
| 출력 | 계정별 JSON과 마지막 집계 JSON |
| 실행 환경 | Python 3.9+, `requests` |
| 배포 | Windows, Linux, Qinglong, GitHub Actions |
| 성공 | `claimed_today=true`, 보상이 0보다 크면 잔액 증가도 필요 |

## 흐름

```text
GET checkDayTask
  ├─ claimed_today=true  -> ALREADY_CLAIMED
  └─ claimed_today=false -> GET points/detail
                            -> GET checkTask?type=daily_login
                            -> GET checkDayTask
                            -> GET points/detail
```

HTTP 200 또는 claim 성공만으로는 완료가 아닙니다.

## 자격 증명

다중 계정 형식:

```text
label|userId|operationToken|operToken
```

`operToken`은 비어 있을 수 있지만 마지막 구분자는 유지합니다.

| 변수 | 필수 | 의미 |
| :--- | :---: | :--- |
| `TELEAGENT_USER_ID` | 예 | portal `userId` 헤더 |
| `TELEAGENT_OPERATION_TOKEN` | 예 | `operationToken` Cookie 및 `X-Token` |
| `TELEAGENT_OPER_TOKEN` | 아니요 | `operToken` Cookie |

실제 userId, Token, Cookie, 보고서, 스크린샷을 커밋하지 마세요.

## 로컬 실행

```bash
python -m pip install -r requirements.txt
export TELEAGENT_USER_ID='v1_public_123456'
export TELEAGENT_OPERATION_TOKEN='<operationToken>'
export TELEAGENT_OPER_TOKEN='<operToken>'
python teleagent_daily.py
```

상태만 확인:

```bash
python teleagent_daily.py --query
```

## Qinglong

1. `requests`를 설치합니다.
2. `teleagent_daily.py`를 업로드합니다.
3. `TELEAGENT_ACCOUNTS` 또는 단일 계정 변수를 설정합니다.
4. `task teleagent_daily.py` 예약 작업을 만듭니다.
5. 베이징 시간 `08:17`에 하루 한 번 실행합니다.

## GitHub Actions

`main` push에서는 테스트를 실행합니다. 일일 예약 실행은 수령 후 JSON 보고서 artifact를 업로드합니다. Secret이 없으면 예약 수령은 SKIPPED notice를 남기고 정상 종료합니다.

| Secret | 필수 | 값 |
| :--- | :---: | :--- |
| `TELEAGENT_ACCOUNTS` | 둘 중 하나 | 다중 계정 자격 증명 |
| `TELEAGENT_USER_ID` | 둘 중 하나 | 단일 계정 userId |
| `TELEAGENT_OPERATION_TOKEN` | 둘 중 하나 | 단일 계정 operationToken |
| `TELEAGENT_OPER_TOKEN` | 아니요 | 단일 계정 operToken |

예약은 UTC `17 0 * * *`, 베이징 시간 `08:17`입니다.

## 성공 기준

- `ALREADY_CLAIMED`: 실행 전 `claimed_today=true`.
- `CLAIMED`: 실행 후 `claimed_today=true`.
- 보상이 0보다 크면 포인트 잔액도 증가해야 합니다.
- `CLAIM_NOT_APPLIED`, `CREDIT_UNCONFIRMED`, `INACTIVE`는 실패입니다.

## 테스트

```bash
python -m unittest discover -s tests -v
python -m compileall -q .
python -m ruff check teleagent_daily.py tests
```

테스트는 fake session을 사용하며 실제 서비스에 연결하지 않습니다.

## 개인정보

이 저장소는 자격 증명이나 개인정보를 저장하지 않습니다. 보고서, Cookie, 인증 파일, 로그는 Git에서 제외됩니다.

## 면책

합법적인 개인 자동화에 사용하세요. 혜택 규칙, 인터페이스, 자격, 잔액은 서비스 제공자가 관리합니다.

---

[중국어 README로 돌아가기](../README.md) · [사용 규칙](../NOTICE.md) · [후원 및 Star History](../README.md#star-trail)

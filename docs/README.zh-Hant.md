<div align="center">

# 🛰️ TeleAgent Daily

**TeleAgent 每日登入積分 · 多帳號隔離 · status → claim → status / points 嚴格回讀**

[简体中文](../README.md) · [English](README.en.md) · [繁體中文](README.zh-Hant.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Português (BR)](README.pt-BR.md)

</div>

> [!IMPORTANT]
> 本專案永久免費。禁止倒賣、付費包裝、代部署收費、搬運引流、冒充作者或刪除版權資訊。完整規則見 [NOTICE.md](../NOTICE.md)。

## 功能

TeleAgent Daily 會檢查每日登入任務，可領取時提交一次領取，並再次讀取任務狀態與積分餘額。

| 項目 | 說明 |
| :--- | :--- |
| 輸入 | `TELEAGENT_ACCOUNTS` 或單帳號環境變數 |
| 輸出 | 每帳號 JSON 與最後一筆彙總 JSON |
| 執行環境 | Python 3.9+、`requests` |
| 部署 | Windows、Linux、青龍、GitHub Actions |
| 成功 | `claimed_today=true`，公告獎勵大於 0 時積分必須增加 |

## 流程

```text
GET checkDayTask
  ├─ claimed_today=true  -> ALREADY_CLAIMED
  └─ claimed_today=false -> GET points/detail
                            -> GET checkTask?type=daily_login
                            -> GET checkDayTask
                            -> GET points/detail
```

只有 HTTP 200 或領取接口成功回執，不算完成。

## 憑據

多帳號格式：

```text
備註|userId|operationToken|operToken
```

`operToken` 可以為空，但最後分隔符要保留。

| 變數 | 必填 | 說明 |
| :--- | :---: | :--- |
| `TELEAGENT_USER_ID` | 是 | portal 的 `userId` 請求頭 |
| `TELEAGENT_OPERATION_TOKEN` | 是 | `operationToken` Cookie 與 `X-Token` |
| `TELEAGENT_OPER_TOKEN` | 否 | `operToken` Cookie |

請勿提交真實 userId、Token、Cookie、報告或截圖。

## 本機執行

```bash
python -m pip install -r requirements.txt
export TELEAGENT_USER_ID='v1_public_123456'
export TELEAGENT_OPERATION_TOKEN='<operationToken>'
export TELEAGENT_OPER_TOKEN='<operToken>'
python teleagent_daily.py
```

只查狀態：

```bash
python teleagent_daily.py --query
```

## 青龍

1. 安裝 `requests`。
2. 上傳 `teleagent_daily.py`。
3. 設定 `TELEAGENT_ACCOUNTS` 或三個單帳號變數。
4. 建立排程，命令填 `task teleagent_daily.py`。
5. 建議北京時間每天 `08:17` 執行一次。

## GitHub Actions

`main` push 時執行測試；每日排程會領取並上傳 JSON 報告。未設定憑據時，定時任務輸出 SKIPPED notice 並正常結束。

| Secret | 必填 | 值 |
| :--- | :---: | :--- |
| `TELEAGENT_ACCOUNTS` | 二選一 | 多帳號憑據 |
| `TELEAGENT_USER_ID` | 二選一 | 單帳號 userId |
| `TELEAGENT_OPERATION_TOKEN` | 二選一 | 單帳號 operationToken |
| `TELEAGENT_OPER_TOKEN` | 否 | 單帳號 operToken |

排程為 UTC `17 0 * * *`，即北京時間 `08:17`。

## 成功判據

- `ALREADY_CLAIMED`：執行前已領取。
- `CLAIMED`：執行後 `claimed_today=true`。
- 公告獎勵大於 0 時，積分餘額必須增加。
- `CLAIM_NOT_APPLIED`、`CREDIT_UNCONFIRMED`、`INACTIVE` 均為失敗。

## 測試

```bash
python -m unittest discover -s tests -v
python -m compileall -q .
python -m ruff check teleagent_daily.py tests
```

測試使用 fake session，不連線真實服務。

## 隱私

本倉庫不保存憑據或個人資料。報告、Cookie 檔案、認證檔案與日誌均由 Git 忽略。

## 免責聲明

本專案供合法的個人自動化使用。活動規則、介面、資格與積分由服務方決定，使用風險自負。

---

[返回簡體中文 README](../README.md) · [使用規則](../NOTICE.md) · [投喂與星軌](../README.md#star-trail)

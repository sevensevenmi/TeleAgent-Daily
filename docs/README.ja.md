<div align="center">

# 🛰️ TeleAgent Daily

**TeleAgent 毎日ログイン報酬 · 複数アカウント · status → claim → status / points**

[简体中文](../README.md) · [English](README.en.md) · [繁體中文](README.zh-Hant.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Português (BR)](README.pt-BR.md)

</div>

> [!IMPORTANT]
> 本プロジェクトは無料です。転売、有料パッケージ化、有料代行、作者の偽装、著作権表示の削除を禁止します。詳細は [NOTICE.md](../NOTICE.md) を参照してください。

## 機能

TeleAgent Daily は毎日ログインタスクを確認し、受取可能な場合だけ claim を送信し、状態とポイント残高を再取得します。

| 項目 | 内容 |
| :--- | :--- |
| 入力 | `TELEAGENT_ACCOUNTS` または単一アカウント変数 |
| 出力 | アカウント別 JSON と最後の集計 JSON |
| 実行環境 | Python 3.9+、`requests` |
| 配備 | Windows、Linux、Qinglong、GitHub Actions |
| 成功 | `claimed_today=true`、報酬が 0 より大きい場合は残高増加も必要 |

## フロー

```text
GET checkDayTask
  ├─ claimed_today=true  -> ALREADY_CLAIMED
  └─ claimed_today=false -> GET points/detail
                            -> GET checkTask?type=daily_login
                            -> GET checkDayTask
                            -> GET points/detail
```

HTTP 200 や claim 成功だけでは完了ではありません。

## 認証情報

複数アカウント形式：

```text
label|userId|operationToken|operToken
```

`operToken` は空でも構いませんが、最後の区切り文字は残します。

| 変数 | 必須 | 内容 |
| :--- | :---: | :--- |
| `TELEAGENT_USER_ID` | はい | portal の `userId` ヘッダー |
| `TELEAGENT_OPERATION_TOKEN` | はい | `operationToken` Cookie と `X-Token` |
| `TELEAGENT_OPER_TOKEN` | いいえ | `operToken` Cookie |

実際の userId、Token、Cookie、レポート、スクリーンショットをコミットしないでください。

## ローカル実行

```bash
python -m pip install -r requirements.txt
export TELEAGENT_USER_ID='v1_public_123456'
export TELEAGENT_OPERATION_TOKEN='<operationToken>'
export TELEAGENT_OPER_TOKEN='<operToken>'
python teleagent_daily.py
```

状態確認のみ：

```bash
python teleagent_daily.py --query
```

## Qinglong

1. `requests` をインストールします。
2. `teleagent_daily.py` をアップロードします。
3. `TELEAGENT_ACCOUNTS` または単一アカウント変数を設定します。
4. `task teleagent_daily.py` をスケジュールします。
5. 北京時間 `08:17` に 1 日 1 回実行します。

## GitHub Actions

`main` への push ではテストを実行します。毎日のスケジュールでは受取と JSON レポート artifact のアップロードを行います。Secret がない場合、定時受取は SKIPPED notice を出して正常終了します。

| Secret | 必須 | 値 |
| :--- | :---: | :--- |
| `TELEAGENT_ACCOUNTS` | どちらか | 複数アカウント認証情報 |
| `TELEAGENT_USER_ID` | どちらか | 単一アカウント userId |
| `TELEAGENT_OPERATION_TOKEN` | どちらか | 単一アカウント operationToken |
| `TELEAGENT_OPER_TOKEN` | いいえ | 単一アカウント operToken |

スケジュールは UTC `17 0 * * *`、北京時間 `08:17` です。

## 成功条件

- `ALREADY_CLAIMED`: 実行前 `claimed_today=true`。
- `CLAIMED`: 実行後 `claimed_today=true`。
- 報酬が 0 より大きい場合はポイント残高の増加も必要。
- `CLAIM_NOT_APPLIED`、`CREDIT_UNCONFIRMED`、`INACTIVE` は失敗です。

## テスト

```bash
python -m unittest discover -s tests -v
python -m compileall -q .
python -m ruff check teleagent_daily.py tests
```

テストは fake session を使用し、実際のサービスへ接続しません。

## プライバシー

本リポジトリは認証情報や個人情報を保存しません。レポート、Cookie、認証ファイル、ログは Git の対象外です。

## 免責事項

合法的な個人自動化のために使用してください。特典ルール、インターフェース、資格、残高はサービス提供者が管理します。

---

[中国語 README に戻る](../README.md) · [利用規則](../NOTICE.md) · [投げ銭と Star History](../README.md#star-trail)

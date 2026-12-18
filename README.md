<div align="center">

<sub><strong>L0NE-6 · TELEAGENT SIGNAL</strong></sub>

# 🛰️ TeleAgent Daily

**TeleAgent 每日登录积分 · 多账号隔离 · task status → claim → status / points 严格回读**

> 当前版本：**v1.0.0**（2026-11-24） · 独立仓库维护版 · 单文件运行 · 不把 HTTP 200 冒充成功

[简体中文](README.md) · [English](docs/README.en.md) · [繁體中文](docs/README.zh-Hant.md) · [日本語](docs/README.ja.md) · [한국어](docs/README.ko.md) · [Português (BR)](docs/README.pt-BR.md)

🔁 多账号隔离 · 🧾 JSON 报告 · ✅ 状态与积分双回读 · 🛡️ 凭据脱敏 · 🐧 青龙友好 · ☁️ GitHub Actions · 🧪 单元测试

<img src="https://img.shields.io/github/v/release/L0NE-6/TeleAgent-Daily?style=for-the-badge&label=Release&color=2ea44f&logo=github" />
<img src="https://img.shields.io/github/stars/L0NE-6/TeleAgent-Daily?style=for-the-badge&label=Stars&color=FFC75F&logo=github" />
<img src="https://img.shields.io/badge/Python-3.9+-3776AB?style=for-the-badge&logo=python&logoColor=white" />
<img src="https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20%E9%9D%92%E9%BE%99-4EAA25?style=for-the-badge&logo=linux&logoColor=white" />
<img src="https://img.shields.io/badge/Deploy-%E9%9D%92%E9%BE%99%20%7C%20GitHub%20Actions-2088FF?style=for-the-badge&logo=githubactions&logoColor=white" />
<img src="https://img.shields.io/badge/License-MIT-F472B6?style=for-the-badge" />

[✨ 速览](#quick-overview) · [🔐 凭据](#credentials) · [🐧 青龙](#qinglong) · [☁️ Actions](#actions) · [✅ 判据](#success) · [🧠 原则](#design) · [📁 目录](#directory) · [🚫 边界](#usage-policy) · [✦ 星轨](#star-trail)

</div>

---

<a id="usage-policy"></a>
## 🚫 使用边界与转载声明

> [!IMPORTANT]
> **官方版本永久免费。禁止倒卖。** 未经作者书面许可，禁止付费包装、搬运引流、冒充作者，或使用作者身份与收款码制造官方授权假象。

本仓库、脚本、部署说明和 Release 下载始终免费公开。禁止把本项目包装为付费资源、内部版、独家版、会员权益、收费课程、代部署服务或包更新服务；禁止搬运到其他账号、群组、频道、网盘、电商和付费平台进行涨粉、截流、倒卖或引流；禁止删除作者与版权信息后冒充原创。

完整规则见 **[NOTICE.md](NOTICE.md)**。

---

<a id="quick-overview"></a>
## ✨ 30 秒速览

| 维度 | 说明 |
| :--- | :--- |
| **做什么** | 检查 TeleAgent 每日登录任务，未领取时领取，并回读任务状态与积分余额。 |
| **输入** | `TELEAGENT_ACCOUNTS` 多账号，或 `TELEAGENT_USER_ID` + `TELEAGENT_OPERATION_TOKEN` 单账号。 |
| **输出** | 每账号一条 JSON、最后一条汇总 JSON、任务状态、积分余额、积分差额。 |
| **部署** | Windows、Linux、青龙面板、GitHub Actions。 |
| **依赖** | Python 3.9+；运行时仅依赖 `requests`。 |
| **成功判据** | 领取后 `claimed_today=true`，且公告奖励大于 0 时积分余额必须正增长。 |

## ✨ 这是什么

TeleAgent Daily 是 L0NE-6 独立维护的单文件每日奖励脚本。它只处理 TeleAgent 门户的 `daily_login` 任务：

1. 读取任务是否可见、是否已领取和公告奖励；
2. 已领取时直接返回 `ALREADY_CLAIMED`；
3. 未领取时调用 `checkTask?type=daily_login`；
4. 再读任务状态，确认 `claimed_today=true`；
5. 公告奖励大于 0 时，继续比较积分余额是否真实增加；
6. 输出逐账号 JSON 和最终汇总，不把单次 HTTP 200 当作成功。

---

## 🔁 回读流程

```text
GET /companyStore/v2/checkDayTask
  |
  +-- claimed_today=true -> ALREADY_CLAIMED
  |
  +-- false -> GET /points/detail
                |
                +-> GET /companyStore/checkTask?type=daily_login
                +-> GET checkDayTask again
                +-> GET points/detail again
                +-> CLAIMED / CLAIM_NOT_APPLIED / CREDIT_UNCONFIRMED
```

### 结果判定

| 场景 | 结论 |
| :--- | :--- |
| 领取前 `claimed_today=true` | `ALREADY_CLAIMED` |
| POST 后状态翻转且积分增加 | `CLAIMED` |
| POST 后状态翻转但积分未增加 | `CREDIT_UNCONFIRMED`，失败 |
| POST 后 `claimed_today=false` | `CLAIM_NOT_APPLIED`，失败 |
| 登录页、302、401/403 | `AUTH_EXPIRED`，失败 |
| 活动不可见 | `INACTIVE`，失败 |

---

<a id="credentials"></a>
## 🔐 凭据格式

### 多账号

`TELEAGENT_ACCOUNTS` 每行一个账号：

```text
备注|userId|operationToken|operToken
```

示例：

```text
账号一|v1_public_123456|operation-token-one|oper-token-one
账号二|v1_public_987654|operation-token-two|oper-token-two
```

`operToken` 可以为空，但最后的分隔符要保留：

```text
账号三|v1_public_555555|operation-token-three|
```

### 单账号

| 变量 | 必填 | 说明 |
| :--- | :---: | :--- |
| `TELEAGENT_USER_ID` | ✅ | TeleAgent portal 的 `userId` 请求头。 |
| `TELEAGENT_OPERATION_TOKEN` | ✅ | `operationToken` Cookie，同时作为 `X-Token`。 |
| `TELEAGENT_OPER_TOKEN` | ⬜ | `operToken` Cookie。 |
| `TELEAGENT_BASE_URL` | ⬜ | 仅用于自建测试或接口迁移。 |

关键值来自 `agent.teleai.com.cn` 域下的登录会话。只从你自己的客户端或浏览器请求中提取，不要上传到仓库、Issue、网盘或群聊。

脚本输出只显示掩码后的备注，不显示 `userId`、`operationToken` 或 `operToken`。

---

<a id="quickstart"></a>
## 🚀 本地快速开始

```powershell
python -m pip install -r requirements.txt

$env:TELEAGENT_USER_ID = "v1_public_123456"
$env:TELEAGENT_OPERATION_TOKEN = "<operationToken>"
$env:TELEAGENT_OPER_TOKEN = "<operToken>"
python teleagent_daily.py
```

多账号：

```powershell
$env:TELEAGENT_ACCOUNTS = @"
账号一|v1_public_123456|<operationToken>|<operToken>
账号二|v1_public_987654|<operationToken>|<operToken>
"@
python teleagent_daily.py
```

只查状态：

```powershell
python teleagent_daily.py --query
```

只运行第二个账号：

```powershell
python teleagent_daily.py --only 2
```

---

<a id="qinglong"></a>
## 🐧 青龙面板部署

| 步骤 | 操作 |
| :---: | :--- |
| **1** | 依赖管理安装 `requests`。 |
| **2** | 上传 `teleagent_daily.py`。 |
| **3** | 环境变量新增 `TELEAGENT_ACCOUNTS` 或单账号三变量。 |
| **4** | 新建定时任务，命令填 `task teleagent_daily.py`。 |
| **5** | 建议北京时间每天 `08:17` 运行一次。 |

> 青龙任务优先使用 `task teleagent_daily.py`，确保面板环境变量被注入。

---

<a id="actions"></a>
## ☁️ GitHub Actions 部署

本仓库内置 [`.github/workflows/teleagent.yml`](.github/workflows/teleagent.yml)。

| 事件 | 行为 |
| :--- | :--- |
| `push` 到 `main` | 运行 unittest、compileall 和 ruff。 |
| `schedule` | 每天先测试，再领取并上传 JSON 报告。 |
| `workflow_dispatch` | 手动执行同一套流程。 |

未配置凭据时，定时领取会输出明确 SKIPPED notice 并成功结束；配置凭据后，脚本异常仍保持失败状态。

### Secrets

| Secret | 必填 | 值 |
| :--- | :---: | :--- |
| `TELEAGENT_ACCOUNTS` | 二选一 | 多账号凭据，每行一个。 |
| `TELEAGENT_USER_ID` | 二选一 | 单账号 userId。 |
| `TELEAGENT_OPERATION_TOKEN` | 二选一 | 单账号 operationToken。 |
| `TELEAGENT_OPER_TOKEN` | ⬜ | 单账号 operToken。 |

内置定时为北京时间 `08:17`，UTC cron `17 0 * * *`。GitHub schedule 可能延迟或被跳过。

---

## ⌨️ 命令行与输出

```bash
python teleagent_daily.py
python teleagent_daily.py --query
python teleagent_daily.py status
python teleagent_daily.py --only 1
```

| 退出码 | 含义 |
| :---: | :--- |
| `0` | 所有账号均为可信成功 |
| `1` | 至少一个账号失败或回读未确认 |
| `2` | 未配置凭据或配置格式错误 |

输出为 JSON Lines：每个账号一行，最后一行是汇总。

单账号结果字段：

| 字段 | 说明 |
| :--- | :--- |
| `account` | 掩码后的账号标签 |
| `result` | 结果码 |
| `ok` | 是否达到可信成功条件 |
| `before_claimed_today` | 领取前状态 |
| `after_claimed_today` | 领取后状态 |
| `claimable_points` | 任务公告奖励 |
| `points_balance_before` | 领取前积分余额 |
| `points_balance_after` | 领取后积分余额 |
| `credit` | 本次确认增加的积分 |
| `total_days` | 累计签到天数 |
| `total_points` | 累计签到积分 |
| `points_error` | 积分读取失败原因 |

---

## 🧭 结果码

| 结果码 | 是否成功 | 含义 |
| :--- | :---: | :--- |
| `CLAIMED` | ✅ | 状态翻转且积分余额已确认 |
| `ALREADY_CLAIMED` | ✅ | 运行前已领取 |
| `AVAILABLE` | ✅ | 查询模式确认可领取 |
| `AUTH_EXPIRED` | ❌ | 登录态过期 |
| `INACTIVE` | ❌ | 当前账号没有可见签到任务 |
| `CLAIM_NOT_APPLIED` | ❌ | 提交领取后状态未翻转 |
| `CREDIT_UNCONFIRMED` | ❌ | 状态已翻转但积分没有增加 |
| `STATUS_UNRECOGNIZED` | ❌ | 状态字段缺失或无法解析 |
| `RATE_LIMITED` | ❌ | HTTP 429 |
| `BUSINESS_ERROR` | ❌ | 服务端业务错误 |
| `HTTP_ERROR` | ❌ | 非 2xx HTTP 错误 |
| `NETWORK_ERROR` | ❌ | 网络异常 |
| `INVALID_JSON` | ❌ | 回包不是 JSON |
| `INVALID_RESPONSE` | ❌ | 回包结构错误 |
| `CONFIG_ERROR` | ❌ | 环境变量或基址配置错误 |

---

<a id="success"></a>
## ✅ 成功判据

本项目不把“脚本跑了”“HTTP 200”“领取接口返回成功”单独当成成功。

| 场景 | 必须满足 |
| :--- | :--- |
| 今日已领取 | `daily_task.claimed_today=true` |
| 今日新领取 | 领取后 `claimed_today=true` |
| 公告奖励大于 0 | 领取后积分余额必须增加 |

若状态翻转但积分余额没有增加，结果是 `CREDIT_UNCONFIRMED`，不是成功。

---

## 🎯 任务中心（积分福利社）

- 每日登录积分沿用 `v2/checkDayTask` + `checkTask?type=daily_login` 双回读。
- 福利社：`GET /companyStore/v3/checkDayTask?theme=light` 读取 `activity_data[]`，对 `action_type=api` 且 `action_status` 为 `incomplete`/`not_joined`/`fixed` 的活动直接 `GET jump_url`（去掉 `/superCowork/sapi` 后拼回网关）领取，并回读确认；同时读取 `GET /companyStore/checkTask` 列表（`first_login` / `monthly_basic`）。
- 不自动处理：`web` / `view` / `popup` 类活动（需页面或桌面端交互）、21 天打卡上报（需桌面端真实事件）。

## 🧪 测试与静态检查

```powershell
python -m unittest discover -s tests -v
python -m compileall -q .
python -m ruff check teleagent_daily.py tests
```

测试全部使用 fake response / fake session：

- 已领取时跳过领取接口；
- 未领取、领取、状态翻转、积分增加；
- 状态未翻转；
- 状态翻转但积分未增加；
- 活动不可见；
- 401/403 登录失效；
- 多账号隔离、标签掩码和敏感值脱敏。

---

<a id="design"></a>
## 🧠 设计原则

- **先读后领**：已领取不重复提交；
- **双证据成功**：任务状态翻转，奖励大于 0 时还要看到余额正增长；
- **账号隔离**：每账号独立 Session，单账号失败不阻断后续；
- **失败可归因**：登录失效、任务不可见、未落账、余额未增加分别报告；
- **不伪造余额**：积分读取失败时保留 `points_error`，不猜测到账；
- **最小暴露**：`userId`、`operationToken`、`operToken` 不写入 JSON 和日志；
- **最小依赖**：运行时仅依赖 `requests`。

---

## 🔒 隐私说明

本仓库不包含任何账号、userId、Token、Cookie、JWT、设备号、认证文件或运行日志。所有凭据均由环境变量、GitHub Secrets 或你自己的运行环境注入。

请勿提交 `teleagent-report.json`、`teleagent-report.jsonl`、账号 JSON、Cookie 文本、截图和完整运行日志。

---

<a id="directory"></a>
## 📁 目录结构

```text
TeleAgent-Daily/
├── .github/workflows/teleagent.yml
├── assets/
│   ├── donate-alipay.jpg
│   └── donate-wechat.png
├── docs/
│   ├── README.en.md
│   ├── README.zh-Hant.md
│   ├── README.ja.md
│   ├── README.ko.md
│   └── README.pt-BR.md
├── tests/test_teleagent_daily.py
├── teleagent_daily.py
├── CHANGELOG.md
├── LICENSE
├── NOTICE.md
├── THIRD_PARTY_NOTICES.md
├── pyproject.toml
├── requirements.txt
└── README.md
```

---

## 📦 版本与发布

- 当前版本：`v1.0.0`（2026-11-24）；
- 每次协议、字段、状态判据或脚本行为变化单独发布版本；
- Release 附带完整 ZIP、单文件脚本和 `SHA256SUMS.txt`；
- 公开包不包含 `userId`、Token、Cookie、报告或运行日志。

下载页：<https://github.com/L0NE-6/TeleAgent-Daily/releases>

---

## ☕ 支持与投喂

脚本完全免费，无广告、无功能限制。如果它确实帮你省了时间，欢迎自愿赞赏。

<p align="center">
  <img src="assets/donate-wechat.png" width="260" alt="微信赞赏码" />
  &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;
  <img src="assets/donate-alipay.jpg" width="260" alt="支付宝收款码" />
</p>
<p align="center"><sub>💚 微信支付（左） &nbsp;|&nbsp; 💙 支付宝（右）</sub></p>

> 收款码仅用于向作者自愿赞赏。任何第三方以代下载、代部署、内部资源或会员群为由收费，均与作者无关。

---

## ⚠️ 免责声明

本项目用于个人学习和合法的个人自动化。TeleAgent 的活动规则、接口、积分口径和账号资格由服务方决定；使用前请确认对应服务条款，并自行承担账号、网络、活动和接口变化带来的风险。

---

## 💬 反馈与贡献

- [提交 Issue](https://github.com/L0NE-6/TeleAgent-Daily/issues)
- [发起 Pull Request](https://github.com/L0NE-6/TeleAgent-Daily/pulls)

反馈问题时，请附脱敏后的任务状态、积分余额变化、HTTP 状态和复现步骤。不要上传真实 `userId`、`operationToken`、`operToken`、Cookie 或完整账号日志。

---

<a id="star-trail"></a>
## ✦ 星轨 Star Trail

<a href="https://star-history.com/#L0NE-6/TeleAgent-Daily&Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=L0NE-6/TeleAgent-Daily&type=Date&theme=dark" />
    <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/svg?repos=L0NE-6/TeleAgent-Daily&type=Date" />
    <img alt="TeleAgent Daily Star Trail" src="https://api.star-history.com/svg?repos=L0NE-6/TeleAgent-Daily&type=Date" />
  </picture>
</a>

---

<div align="center">
  <sub>L0NE-6 · TELEAGENT SIGNAL &nbsp;|&nbsp; 点个 <b>Star</b>，让下一次签到有迹可循 ✨</sub>
</div>

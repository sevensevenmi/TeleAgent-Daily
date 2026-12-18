# Changelog

## [Unreleased]

### Added

- 积分福利社任务中心：读取 `v3/checkDayTask` 的 `activity_data[]`，自动领取 `action_type=api` 的活动并回读确认；读取 `checkTask` 列表（`first_login` / `monthly_basic`）。
- 福利社结果附加到每账号 `welfare` 字段与 `message`，失败不影响每日登录主结论。

All notable changes to TeleAgent Daily are documented in this file.

## [1.0.0] - 2026-11-24

### Added

- Standalone TeleAgent daily login reward runner.
- Multi-account portal credentials with isolated requests sessions.
- Strict `checkDayTask -> checkTask -> checkDayTask` readback.
- Points balance delta confirmation when the task advertises a reward.
- Query mode, single-account selection, JSON Lines output, and aggregate report.
- Tests for already claimed, newly claimed, not applied, hidden task, login
  expiry, redaction, and multi-account isolation.
- Windows, Linux, Qinglong, and GitHub Actions documentation.
- Chinese README, five translated guides, donation QR assets, and MIT metadata.

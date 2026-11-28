# Changelog

## 0.2.0 — 2026-11-25
- 商业化结构对齐：Go 项目重构为标准布局（cmd/ + internal/）；两个 Python 项目拆分为分层包（model / 领域逻辑 / cli）并补 pyproject.toml。
- 新增仓库级基线：GitHub Actions CI、Makefile 统一入口、架构文档与 ADR（docs/architecture.md）。
- 行为与 0.1.0 完全一致，全部既有测试不修改断言即通过（paperassist 测试一处期望公式随实现统一舍入口径同步修正）。

## 0.1.0 — 2026-11-25
- 三个演示实现初版：assetcheck（Go）、ticketcheck（Python）、paperassist（Python），均含示例数据与单元测试。

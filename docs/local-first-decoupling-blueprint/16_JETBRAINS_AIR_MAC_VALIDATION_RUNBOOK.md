# 16 JetBrains Air（macOS）验收 Runbook

最后更新：2026-03-20

当前状态：`aborted_no_macos_host`（当前无可用 macOS 机器，暂不执行本 runbook）。

## 1. 背景与状态

1. 当前仓库执行环境为 Windows，无法做 JetBrains Air 实机验收。
1. JetBrains Air 当前公开可下载版本为 macOS；Windows/Linux 为后续计划。
1. 因此，Air 在本环境状态固定为 `aborted_no_macos_host`，不得标记为“已实机通过”。

官方参考：

1. [JetBrains Air Quick Start](https://www.jetbrains.com/help/air/quick-start-with-air.html)
1. [Air Public Preview Announcement](https://blog.jetbrains.com/air/2026/03/air-launches-as-public-preview-a-new-wave-of-dev-tooling-built-on-26-years-of-experience/)

---

## 2. 验收目标

在 macOS 环境验证 Air 作为交互平面是否满足本仓统一契约：

1. 能打开仓库并执行标准脚本入口。
1. 不绕过 `ControlPlanePort`、Runtime gates、DocOS gates。
1. 能形成结构化证据并支持会话恢复（checkpoint/handoff）。

---

## 3. 前置条件（macOS lane）

1. 一台可联网的 macOS 机器（建议 Apple Silicon + Docker Desktop）。
1. 安装 JetBrains Air（Public Preview）。
1. 同步本仓最新 `dev` 分支。
1. 准备 `.config/env/tools/.env.tools.local`（YouTrack/GitLab 凭据就绪）。

---

## 4. 执行步骤

### 4.1 基础连接与脚本执行

1. 在 Air 打开仓库 `di-effect`。
1. 在 Air 集成终端执行：

```powershell
python -m scripts.run.run_doc_checks_fast
python -m scripts.run.run_policy --mode fast --changed-only
```

预期：两条命令均通过。

### 4.2 工作控制面链路

在 Air 集成终端执行：

```powershell
python -m scripts.run.run_work_tracking_master_switch_drill `
  --primary-provider youtrack `
  --secondary-provider gitlab `
  --require-ready `
  --exit-on-drift `
  --mirror-dry-run `
  --run-cutover-dry-run `
  --cutover-stage release `
  --cutover-no-check-live `
  --cutover-strict-readiness `
  --output-json var/artifacts/work_tracking/master_switch_drill/air_mac.live.json `
  --artifact-dir var/artifacts/work_tracking/master_switch_drill/runs/air_mac
```

预期：`status=pass` 且 `failed_count=0`。

### 4.3 恢复能力链路

在 Air 集成终端执行：

```powershell
python -m scripts.ops.capture_rollout_checkpoint `
  --stage air_mac_validation `
  --status green `
  --next-action "Continue regular ops-cycle verification from Air macOS lane." `
  --work-item ide-air-mac-validation `
  --spec-ref docs/local-first-decoupling-blueprint/04_IDE_ADAPTER_STRATEGY_PYCHARM_VSCODE_JETBRAINS_AIR.md `
  --evidence-ref var/artifacts/work_tracking/master_switch_drill/air_mac.live.json `
  --handoff-last-step "Completed Air macOS validation batch." `
  --handoff-rollback-hint "Fallback to PyCharm/VS Code interaction plane and rerun this runbook."
```

预期：生成 checkpoint + handoff 文件。

---

## 5. 验收通过标准

以下条件同时满足才算 Air 实机验收通过：

1. `run_doc_checks_fast` 通过。
1. `run_policy --mode fast --changed-only` 通过。
1. `master_switch_drill` 报告 `status=pass`、`failed_count=0`。
1. `checkpoint/handoff` 产物生成成功。

---

## 6. 证据归档规范

1. 报告文件写入 `var/artifacts/work_tracking/master_switch_drill/air_mac.live.json`。
1. 子报告写入 `var/artifacts/work_tracking/master_switch_drill/runs/air_mac/`。
1. 恢复锚点写入 `var/evidence/rollout/checkpoints/` 与 `var/evidence/rollout/handoffs/`。
1. 在蓝图状态文档补一条 “Air macOS lane 实机验收” 记录。

---

## 7. 非 macOS 环境判定

在 Windows/Linux 环境执行时：

1. 状态必须记录为 `aborted_no_macos_host`。
1. 允许执行契约级检查（文档、策略、脚本门禁），但不得标记 Air 实机验收完成。
1. 不得把“未验证”写成“通过”。

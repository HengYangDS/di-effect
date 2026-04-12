# Trigger-Based Execution Entry and Handoff Hardening Plan

- **Status**: Active
- **Last Updated**: 2026-03-24

最后更新：2026-03-21

## 目标

在“停止节奏型目标”前提下，把日常治理从“人工拼接命令”升级为“触发即执行、执行即留痕、留痕可恢复”。

本文件覆盖两条主线：

1. 阶段 1：触发式统一执行入口。
1. 阶段 2：checkpoint/handoff 可恢复性硬化。

______________________________________________________________________

## 阶段 1（触发式统一执行入口）

### 设计

新增统一入口脚本：

`python -m scripts.run.run_problem_triggered_acceptance --trigger <type>`

触发类型：

1. `code_change`
1. `control_plane_risk`
1. `high_risk_or_regression`

### 触发矩阵

1. `code_change`

   - `run_doc_checks_fast`
   - `run_policy --mode fast --changed-only`

1. `control_plane_risk`

   - `run_work_tracking_cutover_dry_run`
   - `run_work_tracking_master_switch_drill`
   - `run_work_tracking_dual_track_reconcile`

1. `high_risk_or_regression`

   - `run_work_tracking_ops_cycle`
   - `run_work_tracking_stability_window`
   - `run_cutover_stage_rollout`

### 证据契约

统一输出：

1. latest：`var/artifacts/autonomy/problem_triggered_acceptance/latest.json`
1. archive：`var/artifacts/autonomy/problem_triggered_acceptance/archive/`
1. index：`var/artifacts/autonomy/problem_triggered_acceptance/index.jsonl`

报告核心字段：

1. `trigger`
1. `steps[*].command/exit_code/stdout_tail/stderr_tail`
1. `summary.status/failed_steps`
1. `next_actions`

______________________________________________________________________

## 阶段 2（Checkpoint/Handoff 可恢复性硬化）

### 痛点

历史 handoff 过于模板化，常见问题：

1. 没有证据路径。
1. 没有可执行恢复命令。
1. `red` 状态下 blocker 仍为空，恢复信息不足。

### 实施

1. `capture_rollout_checkpoint` 新增 `--recovery-command`，并在 handoff 渲染以下章节：

   - `Work Items`
   - `In Progress`
   - `Evidence References`
   - `Spec References`
   - `Recommended Commands`

1. `run_cutover_stage_rollout` 生成阶段 handoff 时：

   - 注入 stage-specific rollback hint
   - 注入默认恢复命令
   - 对失败步骤写入 `--blocked` 与失败命令恢复建议

### 结果目标

1. 新生成 handoff 可直接用于恢复，不依赖额外日志追查。
1. checkpoint JSON 与 handoff markdown 同步包含证据与动作信息。

______________________________________________________________________

## 验收门

1. 单测：

   - `test_run_problem_triggered_acceptance.py`
   - `test_capture_rollout_checkpoint.py`
   - `test_run_cutover_stage_rollout.py`

1. 文档门：`python -m scripts.run.run_doc_checks_fast`

1. 策略门：`python -m scripts.run.run_policy --mode fast --changed-only`

______________________________________________________________________

## 非目标

1. 不恢复周报/月报目标体系。
1. 不引入新的 control-plane 私有旁路。
1. 不修改历史 handoff 文件内容（仅对新产物生效）。

______________________________________________________________________

## 实跑证据（2026-03-20）

1. `code_change`

   - `python -m scripts.run.run_problem_triggered_acceptance --trigger code_change --run-id stage1_stage2_live_smoke`
   - 结果：`status=pass`，`failed_count=0`

1. `control_plane_risk`

   - `python -m scripts.run.run_problem_triggered_acceptance --trigger control_plane_risk --run-id stage1_stage2_live_control_plane_risk`
   - 结果：`status=pass`，`failed_count=0`

1. `high_risk_or_regression`

   - `python -m scripts.run.run_problem_triggered_acceptance --trigger high_risk_or_regression --run-id stage1_stage2_live_high_risk`
   - 结果：`status=pass`，`failed_count=0`

统一证据路径：

1. `var/artifacts/autonomy/problem_triggered_acceptance/latest.json`
1. `var/artifacts/autonomy/problem_triggered_acceptance/index.jsonl`

______________________________________________________________________

## 增量实跑证据（2026-03-21）

1. `code_change`

   - `python -m scripts.run.run_problem_triggered_acceptance --trigger code_change --run-id runmode_20260321_code_change`
   - 结果：`status=pass`，`failed_count=0`

1. `control_plane_risk`

   - `python -m scripts.run.run_problem_triggered_acceptance --trigger control_plane_risk --run-id runmode_20260321_control_plane_risk`
   - 结果：`status=pass`，`failed_count=0`

1. `high_risk_or_regression`

   - `python -m scripts.run.run_problem_triggered_acceptance --trigger high_risk_or_regression --run-id runmode_20260321_high_risk`
   - 结果：`status=pass`，`failed_count=0`

统一证据路径：

1. `var/artifacts/autonomy/problem_triggered_acceptance/latest.json`
1. `var/artifacts/autonomy/problem_triggered_acceptance/index.jsonl`

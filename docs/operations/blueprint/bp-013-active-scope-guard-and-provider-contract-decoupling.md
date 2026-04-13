# P5/P6 Active Scope Guard (Provider Contract Decoupling + Legacy Term Regression Prevention)

- **Status**: Frozen
- **Last Updated**: 2026-03-19

## 本批目标

1. 去掉 provider contract 对 `control_plane` 的硬编码主路径依赖，避免把历史编排器当作核心必选项。
1. 增加活跃范围 legacy 术语防回归门禁，阻断 `legacy task orchestrator/legacy parallel spec runner/legacy goal synthesis adapter` 在当前控制面文件中无上下文回流。

______________________________________________________________________

## 本批落地

1. [`scripts/checks/check_work_tracking_provider_contract.py`](../../../scripts/checks/check_work_tracking_provider_contract.py)：

   - `REQUIRED_CORE_PROVIDERS` 收敛为 `gitlab/youtrack`。
   - 将“非主控 provider 行为校验”改为基于 `allowed` 列表的通用校验，不再写死 `control_plane`。

1. 新增 [`scripts/checks/check_active_legacy_terms.py`](../../../scripts/checks/check_active_legacy_terms.py)：

   - 只扫描活跃控制面文件。
   - 对 `legacy task orchestrator/legacy parallel spec runner/legacy goal synthesis adapter` 进行阻断。
   - 对带 `historical/legacy/transitional/迁移/兼容` 等上下文行放行，避免误伤历史说明语句。

1. [`scripts/maintenance/run_cutover_stage_rollout.py`](../../../scripts/maintenance/run_cutover_stage_rollout.py)：

   - `legacy_erasure` 阶段新增 `active-scope legacy term gate`。

1. 单测补齐：

   - [`tests/unit/scripts/test_check_active_legacy_terms.py`](../../../tests/unit/scripts/test_check_active_legacy_terms.py)
   - [`tests/unit/scripts/test_check_work_tracking_provider_contract.py`](../../../tests/unit/scripts/test_check_work_tracking_provider_contract.py)
   - [`tests/unit/scripts/test_run_cutover_stage_rollout.py`](../../../tests/unit/scripts/test_run_cutover_stage_rollout.py)

______________________________________________________________________

## 设计含义

1. 控制面契约从“依赖某个历史 provider 存在”转为“主控 + 适配 + 其他非主控统一规则”，更容易后续彻底拔除 legacy provider。
1. P6 清理从“人工 grep”升级为“阶段 gate 自动拦截”，能持续防回归。

______________________________________________________________________

## 后续批次

1. 继续收缩活跃文件中的 legacy 术语上下文面，逐步把“允许历史描述”窗口缩到更小范围。
1. 在 `run_policy` 增加可选 `active-scope legacy term` gate，统一日常门禁与 cutover 门禁口径。
1. 对 `docs/planning/cutover/*` 做主题化裁剪，把历史叙述进一步下沉到 archive 面。

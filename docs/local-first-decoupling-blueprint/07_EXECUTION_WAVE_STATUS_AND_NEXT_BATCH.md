# 07 执行波次状态与下一批推进

最后更新：2026-03-20

## 1. 本轮目标

把“蓝图文档”继续落到“可运行、可验证、可切换”的实现面，重点推进三条线：

1. 控制面适配器解耦（GitLab/YouTrack/control_plane 统一端口）。
1. 运行时选择器解耦（work provider 与 runtime provider 分离）。
1. 文档与脚本入口去旧叙事（移除兼容键，主语义保持中性单轨）。

---

## 2. 当前状态（截至本次批量推进）

已完成：

1. 新增任务适配端口实现并支持 `control_plane/gitlab/youtrack`：
   `packages/di-effect-tooling/src/di_effect_tooling/work_tracking/tasks.py`。
1. 机会同步脚本改为通过统一适配端口写任务，默认 provider 已切到 `gitlab`：
   `scripts/maintenance/sync_skill_evolution_tasks.py`、
   `scripts/maintenance/sync_refactor_opportunity_tasks.py`。
1. 新增 runtime 选择模块：
   `packages/di-effect-tooling/src/di_effect_tooling/workflow/runtime_provider.py`。
1. `run_agentic_workflow.py` 已接入 shared runtime 解析、能力判定、摘要元数据扩展。
1. runtime 能力回归修复：
   对未知 runtime provider 返回“能力全禁用”，避免非关键路径提前抛错。
1. 可视化脚本主叙事改为中性语义：
   `scripts/maintenance/generate_agentic_visual_dashboard.py`
   已统一使用 `runtime_tasks/feature_workspaces` 语义键并移除历史兼容键。
1. 蓝图与 SSOT 规划文档持续标注 `Transitional` 与 `Canonical Override`，降低冲突面。
1. 控制面锁检查脚本增强为一体化验收：
   `scripts/checks/check_work_tracking_control_plane_lock.py`
   新增 `--strict-readiness`、`--env-file/--no-env-file`、`--output-json`。
1. YouTrack 通路 PoC 报告升级为结构化证据 schema：
   `scripts/run/run_youtrack_channel_poc.py`
   新增 `schema_version`、`summary`、`diagnostics`、`next_actions`。
1. 已完成本地 Docker + YouTrack 通路实测并产出 live 报告：
   `var/artifacts/work_tracking/youtrack_channel_poc.live.json`。
1. 新增双轨对账脚本（source/target provider state reconcile）：
   `scripts/run/run_work_tracking_dual_track_reconcile.py`，
   支持漂移计数、差异明细、`--exit-on-drift` 和 JSON 证据输出。
1. `run_policy` 已支持可选严格控制面就绪门：
   `DI_EFFECT_POLICY_WORK_TRACKING_STRICT_READINESS=true`
   时会给控制面锁检查追加 `--strict-readiness`。
1. `run_policy` 已支持可选双轨对账 gate：
   `DI_EFFECT_POLICY_WORK_TRACKING_RECONCILE=true`
   时启用 `run_work_tracking_dual_track_reconcile`，可配 `--exit-on-drift` 语义。
1. 新增 cutover dry-run 编排脚本：
   `scripts/run/run_work_tracking_cutover_dry_run.py`
   统一执行控制面锁检查、YouTrack 通道 PoC、双轨对账并输出汇总报告。
1. 已执行 cutover dry-run 联调并产出 live 汇总报告：
   `var/artifacts/work_tracking/cutover_dry_run.live.json`。
1. 控制面锁检查、YouTrack PoC、双轨对账均已支持 fallback：
   当 `DI_EFFECT_YOUTRACK_TOKEN/URL` 缺失或占位时，可由
   `YOUTRACK_MCP_AUTH_HEADER` 与 `YOUTRACK_MCP_URL` 自动补齐。
1. YouTrack 任务适配器已去除对 `tag` 实体的强依赖：
   查询支持 `tag` 失败自动退化到 `project` 检索并按 marker 过滤，
   状态/优先级/scope 支持从描述元数据回填解析。
1. 已完成 live 回填与状态对齐：
   `var/artifacts/work_tracking/dual_track_reconcile.live.json`
   当前为 `status=ok`、`drift_count=0`。
1. cutover dry-run 已全绿：
   `var/artifacts/work_tracking/cutover_dry_run.live.json`
   当前为 `status=pass`、`failed=0`。
1. 已完成 `plan/edit/validate/release` 四阶段全量 cutover 演练，全部通过：
   - `var/artifacts/work_tracking/cutover_dry_run.live.json`（plan）
   - `var/artifacts/work_tracking/cutover_dry_run.edit.live.json`（edit）
   - `var/artifacts/work_tracking/cutover_dry_run.validate.live.json`（validate）
   - `var/artifacts/work_tracking/cutover_dry_run.release.live.json`（release）
1. 已新增阶段汇总证据：
   `var/artifacts/work_tracking/cutover_stage_matrix.live.json`，
   用于单文件读取四阶段结果。
1. 已新增每日对账归档脚本：
   `scripts/run/run_work_tracking_daily_reconcile.py`，
   提供时间戳归档、latest 稳定输出与 NDJSON 历史索引，便于调度与审计。
1. 已验证策略门联动（`fast/changed-only`）在
   `strict-readiness + reconcile(exit-on-drift)` 组合下通过。
1. 已完成 `run_policy --mode full` 全量门禁回归并通过（含 `pydoclint/mypy/ty`）。
1. 已完成任务适配器最小回归用例并通过：
   - `tests/unit/di_effect_tooling/test_work_tracking_tasks.py`
   - `tests/unit/scripts/test_run_work_tracking_dual_track_reconcile.py`
1. 已补齐 `run_agentic_workflow` runtime-provider 覆盖测试并通过：
   - unknown runtime 能力全禁用；
   - `init/execution/commit` 非支持 provider 报错语义；
   - summary 与 weekly-metrics 关键字段完整性断言。
     见：`tests/unit/scripts/test_run_agentic_workflow.py`。
1. 已完成 `run_agentic_workflow.py` runtime command builder 抽象：
   `init/execution/commit` 统一走 provider-builder 分发，保留 `control_plane` 行为不变，
   为后续非 `control_plane` runtime 接入预留标准扩展点。
1. 已接入非 `control_plane` 最小运行时原型 `noop`：
   通过 runtime-provider 契约可显式选择 `--runtime-provider noop`，
   作为过渡占位适配器保留在兼容面，用于快速验证 runtime-builder 扩展点。
   见：`packages/di-effect-tooling/src/di_effect_tooling/workflow/runtime_provider.py`、
   `scripts/run/run_agentic_workflow.py`、
   `tests/unit/di_effect_tooling/test_runtime_provider.py`。
1. 已完成 runtime fallback 默认策略去旧控制面中心化：
   对非原生 work provider（例如 `youtrack`）默认回退到 `noop`，
   不再隐式回退到 `control_plane`；如需本地控制面 runtime 路径必须显式指定
   `--runtime-provider control_plane`。
1. 已完成上下文环境变量单轨导出：
   `run_agentic_workflow` 仅导出 `DI_EFFECT_AGENTIC_*`，
   `legacy context env aliases` 兼容别名已从活跃执行链路移除。
1. 已将 `gitlab` 升级为真实 runtime provider 适配器（非 noop）：
   支持 `init/execution/commit` 三类 builder，并通过
   `run_work_tracking_provider` + `sync_refactor_opportunity_tasks` +
   `sync_specfact_drift_gitlab` 形成最小可运行链路；
   `task_bootstrap/events` 保持关闭，避免引入 legacy-control-plane 事件模型耦合。
1. 已完成 `gitlab` runtime 轻量联调 PoC（`profile=quick`）并产出证据：
   `var/evidence/gitlab-runtime-poc/agentic-workflow-summary.json`、
   `var/evidence/gitlab-runtime-poc/weekly-metrics.json`。
1. 已新增 OpenSpec/SpecKit/SpecFact 工具链探针脚本并补齐单测：
   `scripts/run/run_spec_toolchain_probe.py`、
   `tests/unit/scripts/test_run_spec_toolchain_probe.py`；
   当前 `p1p6` 报告为 `status=pass`：
   `var/artifacts/specs/spec_toolchain_probe.p1p6.json`。
1. 已完成工具链探针验收包升级（schema v2）并产出 live 证据：
   报告新增 `failure_category/remediation/diagnostics/next_actions`，
   可直接用于失败归因与修复闭环；
   `var/artifacts/specs/spec_toolchain_probe.live.json` 当前为 `status=pass`。
1. 已新增 source->target 状态镜像脚本并补齐单测：
   `scripts/run/run_work_tracking_state_mirror.py`、
   `tests/unit/scripts/test_run_work_tracking_state_mirror.py`。
1. 已完成 `youtrack -> gitlab` 镜像 dry-run：
   `var/artifacts/work_tracking/state_mirror.youtrack_to_gitlab.dryrun.p1p6.json`
   （`planned_actions=43`, `failed_actions=0`）。
1. 已完成 `youtrack -> gitlab` 镜像 apply 验证：
   `var/artifacts/work_tracking/state_mirror.youtrack_to_gitlab.apply.p1p6.json`
   （历史批次 `planned_actions=43`, `failed_actions=43`，当时受凭据阻塞）。
1. 已完成最新 `youtrack -> gitlab` 镜像 dry-run/apply live 复验并恢复全绿：
   - `var/artifacts/work_tracking/state_mirror.youtrack_to_gitlab.dryrun.live.json`
   - `var/artifacts/work_tracking/state_mirror.youtrack_to_gitlab.apply.live.json`
     当前均为 `planned_actions=0`, `failed_actions=0`。
1. 已完成最新 `youtrack -> gitlab` 双轨对账 live 复验：
   `var/artifacts/work_tracking/dual_track_reconcile.live.json`
   当前为 `status=ok`, `drift_count=0`。
1. 已完成 `plan/edit/validate/release` 四阶段 `p1p6` cutover dry-run：
   - `var/artifacts/work_tracking/cutover_dry_run.p1p6.plan.json`
   - `var/artifacts/work_tracking/cutover_dry_run.p1p6.edit.json`
   - `var/artifacts/work_tracking/cutover_dry_run.p1p6.validate.json`
   - `var/artifacts/work_tracking/cutover_dry_run.p1p6.release.json`
     当前四阶段均为 `status=pass`, `failed=0`。
1. 已完成 `p1p6` 每日对账归档：
   `var/artifacts/work_tracking/daily_reconcile/p1p6/latest.json`
   （`status=drift`, `drift_count=43`，以 `--allow-drift` 非阻塞模式归档）。
1. 已完成 P5 机会同步链路 dry-run 报告更新：
   - `var/artifacts/skills/opportunity_tasks.p1p6.json`
   - `var/artifacts/refactor/opportunity_tasks.p1p6.json`
   - `var/artifacts/specfact/drift_sync.p1p6.json`
1. 已重跑 P6 遗留清理门禁并通过：
   `check_no_shims_or_deprecated`、
   `check_legacy_selector_residue`、
   `check_opaque_stage_markers`、
   `check_no_backup_artifacts`。
1. 已重跑阶段编排总报告并恢复全绿：
   `var/artifacts/autonomy/cutover_stage_rollout_report.p1p6.json`
   （`failed_stages=0`）。
1. 已新增稳定窗口执行器：
   `scripts/run/run_work_tracking_stability_window.py`，
   支持“先执行一次每日对账 + 评估最近 N 次窗口 + 输出 pass/blocked 报告”。
1. 已补齐稳定窗口单测：
   `tests/unit/scripts/test_run_work_tracking_stability_window.py`，
   覆盖 `enough_runs/drift/status/daily_run_ok` 关键判定路径。
1. 已新增 P2/P3 批次落地手册并纳入蓝图索引：
   `docs/local-first-decoupling-blueprint/08_P2_P3_STABILITY_WINDOW_AND_DOC_GOVERNANCE_PLAYBOOK.md`。
1. 已新增主控回切演练编排器并补齐单测：
   `scripts/run/run_work_tracking_master_switch_drill.py`、
   `tests/unit/scripts/test_run_work_tracking_master_switch_drill.py`；
   支持 forward/rollback 一次执行、单报告汇总，并可选 pre/post cutover bundle。
1. 已恢复 cutover stage 的可选 master-switch gate：
   `scripts/maintenance/run_cutover_stage_rollout.py` 已重新接入
   `DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH*` 全套环境开关，
   可在阶段编排 `operational_closeout` 中按需启用回切演练门禁。
1. cutover stage 已新增可选 master-switch snapshot gate：
   同样在 `operational_closeout` 触发，
   通过 `DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SNAPSHOT*` 开关
   将回切演练结果标准化归档为 `archive/latest/index` 三类证据。
1. `run_policy` 已支持可选 master-switch snapshot gate：
   `DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_SNAPSHOT=true`
   时会调用 `run_work_tracking_master_switch_snapshot`，
   统一完成归档、latest、index 三类周期性证据产出。
1. 已新增统一运维周期编排器：
   `scripts/run/run_work_tracking_ops_cycle.py`，
   在单入口中串行执行 `daily_reconcile + stability_window + master_switch_snapshot`
   并输出周期级 `archive/latest/index` 证据；
   对应单测已补齐：
   `tests/unit/scripts/test_run_work_tracking_ops_cycle.py`。
1. `run_policy` 已支持可选 ops-cycle gate：
   `DI_EFFECT_POLICY_WORK_TRACKING_OPS_CYCLE=true`
   时会调用 `run_work_tracking_ops_cycle`，将日常对账、稳定窗口与快照编排
   收口到单策略门入口，便于 `scheduled`/本地批处理统一执行。
1. 已完成 ops-cycle live 直连验证：
   `var/artifacts/work_tracking/ops_cycle/live.json`
   当前为 `status=pass`、`failed_count=0`。
1. 已完成 ops-cycle policy gate live 验证：
   `var/artifacts/work_tracking/ops_cycle/policy.live.json`
   当前为 `status=pass`、`failed_count=0`。
1. 已完成 provider contract 解耦收口：
   `scripts/checks/check_work_tracking_provider_contract.py`
   不再硬编码要求 `control_plane` 为核心 provider，改为主控/适配/非主控通用校验语义。
1. 已新增活跃范围 legacy 术语门禁并接入 cutover 阶段：
   - `scripts/checks/check_active_legacy_terms.py`
   - `scripts/maintenance/run_cutover_stage_rollout.py`（`legacy_erasure` 新增 `active-scope legacy term gate`）。
1. `run_policy` 已支持可选活跃范围 legacy 术语 gate：
   `DI_EFFECT_POLICY_ACTIVE_SCOPE_LEGACY_TERMS=true`
   时会执行 `scripts.checks.check_active_legacy_terms`，
   将日常 policy 门禁与 cutover `legacy_erasure` 门禁口径对齐。
1. 该 gate 在 `scheduled` 策略模式默认开启（可通过 env 显式关闭），
   同时 `.env.tools.example` 默认值已同步为 `true`。
1. 已新增 `planning/02` 主题裁剪路线图并纳入蓝图索引：
   `13_P6_LEGACY_THEME_PRUNING_ROADMAP.md`，
   作为下一轮“保留/迁移/归档”批次执行基线。
1. 已完成 `planning/02` 第二批主题裁剪落地（Authority/Archive 标注）：
   - `04/07/10/13` 四份主题文档已补齐 `Current Authority` 与 `Archive Candidate` 元数据；
   - `docs/ssot/planning/02/README.md` 已新增 Wave-2 主题映射总表；
   - 迁移窗口阶段已结束，`planning/02` 仅保留最终索引与归档映射。
1. 已新增 `planning/02` 归档候选执行清单：
   `14_P6_LEGACY_ARCHIVE_CANDIDATE_QUEUE.md`，
   明确 `Ready-When-Verified`/`Deferred` 队列状态与 `precheck -> dry-run -> apply -> validate -> release` 批次模板。
1. 已新增归档候选 dry-run 执行器并补齐单测：
   `scripts/run/run_planning_archive_candidate_queue_dry_run.py`、
   `tests/unit/scripts/test_run_planning_archive_candidate_queue_dry_run.py`，
   用于结构一致性校验与可选门禁串行执行（输出 JSON 证据）。
1. 已完成 `planning/02` 首轮 archive apply：
   `04/10/13` 三份历史主题正文已下沉到
   `docs/ssot/planning/00/02_ARCHIVE/`；
   原路径在当批次短暂替换为 pointer 文档用于过渡。
1. 已完成 `planning/02` 第二轮 archive apply：
   `07` 历史总览正文已下沉到
   `docs/ssot/planning/00/02_ARCHIVE/`；
   原路径在当批次短暂替换为 pointer 文档用于过渡。
1. 已完成 `planning/02` 第三轮 cleanup（跳过观察期）：
   `04/07/10/13` 四个 pointer 文档已从 `planning/02` 删除，
   活跃入口和引用已改链到蓝图权威文档或 `00/02_ARCHIVE` 归档路径。
1. 已新增非语义命名防回归 gate 并接入策略门禁（默认开启）：
   - `scripts/checks/check_non_semantic_naming.py`
   - `run_policy` 新增 `DI_EFFECT_POLICY_NON_SEMANTIC_NAMING` 开关
   - 阻断 `planningNN`、`pN-pM`、`pNpM` 在文件名与 `changes/active` `id:` 中回流。
1. 已将 `run_daily_snapshots` 接入可选 `work-tracking ops-cycle` 调度入口，
   并同步更新 `RUN-09` 运维手册与 `scripts/README.md` 说明，
   支持在单日常批次中联动 `policy + work-tracking + golden-path`。
1. 已完成 W3 主控切换 bundle live 复验（YouTrack ↔ GitLab）：
   `var/artifacts/work_tracking/master_switch_drill/live.w3.json`
   当前 `status=pass`、`step_count=8`、`failed_count=0`。
1. 已完成一次上下文恢复 checkpoint/handoff 采集，形成可追溯恢复锚点：
   - `var/evidence/rollout/checkpoints/20260319T174441Z-local-first-decoupling-w3-master-switch.json`
   - `var/evidence/rollout/handoffs/20260319T174441Z-local-first-decoupling-w3-master-switch.md`
1. 已完成 GitLab 适配链路 fresh evidence 复验（dry-run/apply 双路径 + 对账）：
   - `var/artifacts/work_tracking/state_mirror.youtrack_to_gitlab.dryrun.w3.json`
   - `var/artifacts/work_tracking/state_mirror.youtrack_to_gitlab.apply.w3.json`
   - `var/artifacts/work_tracking/dual_track_reconcile.w3.json`
     当前均为 `planned_actions=0`、`failed_actions=0`、`drift_count=0`。
1. 已补齐 `work_tracking=gitlab` 的 MCP profile：
   `agentic-team-gitlab`（extends `agentic-memory`），并完成 live 验证：
   `python -m scripts.run.run_agentic_workflow ... --mcp-profile agentic-team-gitlab --work-provider gitlab`
   当前已消除 `agentic-team + gitlab` 的 profile/provider mismatch。
1. 已将 provider-aware MCP profile 解析扩展到 cutover/master-switch/ops-cycle 主入口：
   `run_work_tracking_cutover_dry_run`、`run_work_tracking_master_switch_drill`、
   `run_work_tracking_master_switch_snapshot`、`run_work_tracking_ops_cycle`
   在 `gitlab` 主控或 lane 场景下默认改用 `agentic-team-gitlab`，
   不再隐式硬编码 `agentic-team`。
1. 已完成 `ops-cycle + master-switch snapshot` 新入口 live 复验：
   `python -m scripts.run.run_work_tracking_ops_cycle --run-id w3_batch2_live --run-master-switch-snapshot --skip-stability-window ...`
   产物 `var/artifacts/work_tracking/ops_cycle/w3_batch2.live.json` 当前为
   `status=pass`、`failed_count=0`。
1. 已完成 `cutover stage rollout` 新一轮 W3 live 演练：
   `python -m scripts.maintenance.run_cutover_stage_rollout --fast --keep-going --capture-checkpoints --report-path var/artifacts/autonomy/cutover_stage_rollout_report.w3_batch3.json ...`
   当前 `failed_stages=0`，八阶段全通过。
1. 已完成 `stability window` 新一轮 W3 live 判定：
   `python -m scripts.run.run_work_tracking_stability_window --run-id w3_batch3_live --run-daily-reconcile --required-runs 5 --max-allowed-drift 0 --require-ok-status ...`
   产物 `var/artifacts/work_tracking/stability_window/w3_batch3.live.json` 当前
   `status=pass`、`evaluated_runs=5`、`peak_drift=0`。
1. 已完成 `planning/02/11` 语义修复并通过门禁：
   旧主叙事命令已切换为 `agentic-team-gitlab`，
   同步修正 OpenSpec 描述为工具能力语义（非伪目录语义）。
1. 已完成规则层与 SSOT 索引的去 legacy control-plane 主叙事批次：
   `rules/*` 与 `.githooks/commit-msg` 改为中性 control-plane 术语，
   历史基线文档已重命名为 `15_HAOS_LEGACY_UNIFIED_BASELINE.md`，并完成
   `REGISTRY/_meta/all_docs` 与跨文档引用链同步。
1. 已完成 W4 `ops_cycle + master_switch_snapshot` live 复验：
   `python -m scripts.run.run_work_tracking_ops_cycle --run-id w4_batch1_live --run-master-switch-snapshot --skip-stability-window --daily-allow-drift --snapshot-allow-drift ...`
   产物 `var/artifacts/work_tracking/ops_cycle/w4_batch1.live.json` 当前为
   `summary.status=pass`、`summary.failed_count=0`。
1. 已完成 W4 `stability_window` live 复验：
   `python -m scripts.run.run_work_tracking_stability_window --run-id w4_batch1_live --run-daily-reconcile --required-runs 5 --max-allowed-drift 0 --require-ok-status ...`
   产物 `var/artifacts/work_tracking/stability_window/w4_batch1.live.json` 当前为
   `summary.status=pass`、`summary.evaluated_runs=5`、`summary.peak_drift=0`。
1. 已完成 W4 `cutover_stage_rollout` live 复验（重跑收敛）：
   `python -m scripts.maintenance.run_cutover_stage_rollout --fast --keep-going --capture-checkpoints --report-path var/artifacts/autonomy/cutover_stage_rollout_report.w4_batch1.rerun.json`
   当前 `failed_stages=0`，八阶段全通过。
1. 已完成 MCP 兼容 profile 收口清理：
   `gitlab-first` 已从 `.config/tooling/mcp/assembly.toml` 的
   `contract_profiles/profiles/gate.provider.foundation` 退役，
   并同步移除策略检查与单测中的硬编码引用（仅在变更记录中保留历史语义说明）。
1. 已完成 W4 `ops_cycle + master_switch_snapshot` 第二轮 live 复验：
   `python -m scripts.run.run_work_tracking_ops_cycle --run-id w4_batch2_live --run-master-switch-snapshot --skip-stability-window --daily-allow-drift --snapshot-allow-drift --output-json var/artifacts/work_tracking/ops_cycle/w4_batch2.live.json ...`
   产物 `var/artifacts/work_tracking/ops_cycle/w4_batch2.live.json` 当前为
   `summary.status=pass`、`summary.failed_count=0`。
1. 已完成 W4 `stability_window` 第二轮 live 复验：
   `python -m scripts.run.run_work_tracking_stability_window --run-id w4_batch2_live --run-daily-reconcile --required-runs 5 --max-allowed-drift 0 --require-ok-status --output-json var/artifacts/work_tracking/stability_window/w4_batch2.live.json ...`
   产物 `var/artifacts/work_tracking/stability_window/w4_batch2.live.json` 当前为
   `summary.status=pass`、`summary.evaluated_runs=5`、`summary.peak_drift=0`。
1. 已完成 W4 `cutover_stage_rollout` 第二轮 live 复验（重跑收敛）：
   `python -m scripts.maintenance.run_cutover_stage_rollout --fast --keep-going --capture-checkpoints --report-path var/artifacts/autonomy/cutover_stage_rollout_report.w4_batch2.rerun.json`
   产物 `var/artifacts/autonomy/cutover_stage_rollout_report.w4_batch2.rerun.json`
   当前为 `ok=true`，`failed_stages=0`（8 stages）。
1. 已完成 DocOS 全批次治理复验并收口：
   `python -m scripts.run.run_docos_rollout --mode apply/check --from batch-00 --to batch-06 --continue-on-error`
   当前已通过，且 `docs/ssot/_meta/registry.toml` 完成 2026-03-20 同步。
1. 已完成 P8 终局“零残留扫描”批次并全绿：
   - `python -m scripts.checks.check_no_shims_or_deprecated`
   - `python -m scripts.checks.check_legacy_selector_residue`
   - `python -m scripts.checks.check_opaque_stage_markers`
   - `python -m scripts.checks.check_no_backup_artifacts`
   - `python -m scripts.checks.check_active_legacy_terms`
   - `python -m scripts.checks.check_non_semantic_naming`
1. 已完成 P8 终局主控切换演练（含 pre/post cutover bundle）：
   `python -m scripts.run.run_work_tracking_master_switch_drill --primary-provider youtrack --secondary-provider gitlab --require-ready --exit-on-drift --mirror-dry-run --run-cutover-dry-run --cutover-stage release --cutover-no-check-live --cutover-strict-readiness --output-json var/artifacts/work_tracking/master_switch_drill/final.live.json --artifact-dir var/artifacts/work_tracking/master_switch_drill/runs/final`
   当前 `status=pass`、`failed_count=0`。
1. 已完成 P8 终局“新会话恢复”锚点采集（checkpoint + handoff）：
   - `var/evidence/rollout/checkpoints/20260320T052422Z-p8-final-acceptance.json`
   - `var/evidence/rollout/handoffs/20260320T052422Z-p8-final-acceptance.md`
1. 已完成 P8 终局验收包文档并冻结执行基线：
   `docs/local-first-decoupling-blueprint/15_P8_FINAL_ACCEPTANCE_AND_BASELINE_FREEZE.md`。
1. 已完成 JetBrains Air 平台状态收口：
   在当前 Windows 环境统一标记为 `aborted_no_macos_host`，
   并新增 macOS 实机验收 runbook：
   `docs/local-first-decoupling-blueprint/16_JETBRAINS_AIR_MAC_VALIDATION_RUNBOOK.md`。
1. 已完成“节奏型运维文档”冻结处理：
   `17/18/19` 三份文档保留为历史证据，不再作为新增目标来源。
1. 已记录 2026-03 全链路彩排证据并封存：
   后续验证改为“问题触发/风险触发/变更触发”模式，不再新增周报/月报型目标。
1. 已完成蓝图入口分层收敛：
   新增 `20_BLUEPRINT_AUTHORITY_AND_HISTORICAL_ENTRY_MAP.md`，
   并将 `README` 重构为“当前权威执行链”与“历史证据链路”双入口，消除混读。
1. 已完成问题导向零残留复验（本批）：
   `check_no_shims_or_deprecated`、
   `check_legacy_selector_residue`、
   `check_opaque_stage_markers`、
   `check_no_backup_artifacts`、
   `check_active_legacy_terms`、
   `check_non_semantic_naming` 全绿；
   `run_docos_rollout --mode check --from batch-00 --to batch-06` 全绿。
1. 已完成触发式统一执行入口：
   新增 `scripts/run/run_problem_triggered_acceptance.py`，
   支持 `code_change/control_plane_risk/high_risk_or_regression` 三类触发链路，
   并统一输出 `latest/archive/index` 证据。
1. 已完成 checkpoint/handoff 可恢复性硬化：
   `capture_rollout_checkpoint` 新增 `recovery_commands`，
   handoff 新增 `Evidence References/Spec References/Recommended Commands`；
   `run_cutover_stage_rollout` 已接入 stage-specific rollback/recovery 与失败 blocker 明细。
1. 已完成三类触发链路实跑复验（全部 `status=pass`）：
   `stage1_stage2_live_smoke`（`code_change`）、
   `stage1_stage2_live_control_plane_risk`（`control_plane_risk`）、
   `stage1_stage2_live_high_risk`（`high_risk_or_regression`）；
   证据写入 `var/artifacts/autonomy/problem_triggered_acceptance/latest.json` 与 `index.ndjson`。

验证状态：

1. `ruff`（相关改动文件）全绿。
1. 关键单测集合全绿（runtime provider、workflow、task adapter、sync scripts、dashboard）。

---

## 3. 波次执行图（W0-W3）

---

## W0（已完成）

1. 基线冻结与冲突矩阵（关键词、路径、冲突归类）。
1. OpenSpec/SpecKit/SpecFact 工具能力契约冻结。
1. 入口文档建立“本地优先 + 可插拔 + 去自造轮子”的统一叙事。

---

## W1（已完成）

1. `workflow.runtime_provider` 已支持 `youtrack` provider-native runtime，不再把 `youtrack` 默认回退到 `noop`。
1. `run_agentic_workflow` 已接入 `youtrack` 的 init/execution/commit 命令构建：
   `Runtime init (youtrack)`、`Runtime autopilot (youtrack)`、`Runtime commit plan/execute (youtrack)`。
1. `work_tracking.tasks` 与 `run_work_tracking_state_mirror` 的错误语义已结构化（`state_error_provider/status/category`），
   并在镜像步骤中把 state-load 异常转为明确失败而不是静默通过。

---

## W2（已完成）

1. `run_work_tracking_cutover_dry_run` 已升级为统一验收入口，链路覆盖：
   `control_plane_lock` + `provider_acceptance(source/target)` + `youtrack_channel_poc` +
   `state_mirror(create/update/transition evidence)` + `dual_track_reconcile`。
1. 单主控锁与 adapter-only 门禁已在同一脚本联动：
   source 使用 strict single-master + MCP profile 对齐；target 使用 adapter-mode gate（不强绑 MCP 主控匹配）。
1. GitLab/YouTrack 任务适配器状态加载错误已统一输出结构化分类，且镜像报告增加 `state_error_count/action_counts`，
   把权限/鉴权/网络/协议问题纳入可消费报告契约。

执行证据（2026-03-20）：

1. `python -m scripts.run.run_work_tracking_cutover_dry_run --profile agentic-team --stage plan --no-check-live --allow-reconcile-drift --mirror-dry-run --output-json var/artifacts/work_tracking/cutover_dry_run.w1w2.json`
1. `python -m scripts.run.run_work_tracking_ops_cycle --run-id w1w2 --skip-stability-window --skip-master-switch-snapshot --output-json var/artifacts/work_tracking/ops_cycle/w1w2.latest.json --archive-dir var/artifacts/work_tracking/ops_cycle/archive --index-file var/artifacts/work_tracking/ops_cycle/index.ndjson`
1. `python -m scripts.run.run_agentic_workflow --profile quick --policy-mode none --test-mode none --docs-mode none --mcp-profile agentic-team --work-provider youtrack --runtime-provider youtrack --allow-adapter-work-provider --allow-work-provider-unready --no-enforce-mcp-gates --no-commit-execute --evidence-tag w1w2_runtime_youtrack_commitplan`

---

## W3（已完成）

1. 旧组件残留清除（legacy task orchestrator/legacy parallel spec runner/legacy goal synthesis adapter）在 `tools/agentic` 与活跃执行链路均已完成收口。
1. DocOS 深度治理批次已执行并完成收口（`batch-00 -> batch-06`）。
1. 主控切换演练（YouTrack ↔ GitLab）与新会话恢复 checkpoint/handoff 已完成终局批次复验并形成证据包。

---

## 4. 下一批落地清单（问题导向）

1. （已完成）OpenSpec/SpecKit/SpecFact：已升级为单一 CLI 验收包（schema v2），
   输出命令结果、失败分类、修复建议与汇总行动项。
1. （已完成）DocOS 深度治理：蓝图目录已收敛为“权威链路 + 历史证据链路”双入口。
1. （已完成）零残留再收敛：legacy 术语与非语义命名检查集已重跑并通过。
1. （已完成）阶段 1：触发式统一执行入口已落地（见 `21` 号文档与脚本实现）。
1. （已完成）阶段 2：handoff 可恢复性硬化已落地（含恢复命令与证据章节）。
1. JetBrains Air：当前因无 macOS 机器，状态固定为 `aborted_no_macos_host`；
   不作为当前窗口执行项。
1. （进行中）执行入口收敛：
   将 `run_problem_triggered_acceptance` 固化为默认执行入口，
   并把历史“手工拼接命令”路径统一标注为迁移期兼容路径。
1. （待执行）迁移窗口收口：
   迁移窗口结束后删除已标注废弃的手工入口残留文档片段与调用示例。

---

## 5. 阶段验收门（每批次必须通过）

1. 代码门：`ruff + pytest`（改动域最小必跑集）。
1. 控制面门：provider readiness + single-master + adapter-only。
1. 文档门：新增/修改文档必须有“最后更新”和权威引用关系。
1. 兼容门：旧键或旧入口若保留，必须显式标注 `Transitional` 与移除窗口。

---

## 6. 风险与止损

1. 风险：双轨期状态漂移。
   止损：每日对账，误差超阈值立即降级单轨。
1. 风险：脚本层去旧命名导致下游解析失败。
   止损：提前发布迁移窗口公告，明确 `DI_EFFECT_AGENTIC_*` 单轨键并提供一次性迁移脚本。
1. 风险：文档批量清理引发知识断层。
   止损：按主题批次推进，每批附替代入口与回滚说明。

# 08 P2/P3 落地手册（稳定窗口 + 文档深治）

最后更新：2026-03-18

## 1. 目标

把“已切换 YouTrack 单主控”从一次性通过，升级为持续稳定能力：

1. P2：连续窗口内验证 `YouTrack -> GitLab` 对账稳定（`drift_count=0`）。
1. P3：把 OpenSpec/SpecKit/SpecFact/DocOS 的边界写成执行规程，修复术语混称和文档冲突。

---

## 2. P2 稳定窗口执行规程

新增执行器：

- `python -m scripts.run.run_work_tracking_stability_window`

该执行器做三件事：

1. 可选先执行一次 `run_work_tracking_daily_reconcile`（生成最新快照与索引行）。
1. 从 `reconcile_daily/index.ndjson` 读取最近 N 次对账结果。
1. 输出 `pass/blocked` 判定，并归档稳定窗口报告。

默认关键参数：

1. `--required-runs 5`
1. `--max-allowed-drift 0`
1. `--require-ok-status`
1. `--run-daily-reconcile`

输出：

1. latest：`var/artifacts/work_tracking/stability_window/latest.json`
1. archive：`var/artifacts/work_tracking/stability_window/archive/stability_window.<run_id>.json`
1. index：`var/artifacts/work_tracking/stability_window/index.ndjson`

推荐调度：

1. 工作日每天执行一次，持续 5-10 天。
1. `summary.status` 必须连续为 `pass`。
1. 任一窗口 `blocked`，立即保留证据并进入回归修复。

策略门禁接入（可选）：

1. `DI_EFFECT_POLICY_WORK_TRACKING_STABILITY_WINDOW=true`
1. `DI_EFFECT_POLICY_WORK_TRACKING_STABILITY_REQUIRED_RUNS=5`
1. `DI_EFFECT_POLICY_WORK_TRACKING_STABILITY_MAX_ALLOWED_DRIFT=0`
1. `DI_EFFECT_POLICY_WORK_TRACKING_STABILITY_REQUIRE_OK_STATUS=true`
1. `DI_EFFECT_POLICY_WORK_TRACKING_STABILITY_RUN_DAILY=false`
1. `DI_EFFECT_POLICY_WORK_TRACKING_STABILITY_DAILY_EXIT_ON_DRIFT=false`
1. `DI_EFFECT_POLICY_WORK_TRACKING_STABILITY_DAILY_INDEX=var/artifacts/work_tracking/daily_reconcile/switch_youtrack/index.ndjson`
1. `DI_EFFECT_POLICY_WORK_TRACKING_STABILITY_OUTPUT_JSON=var/artifacts/work_tracking/stability_window/switch_youtrack/policy.json`

阶段编排接入（可选）：

1. `DI_EFFECT_CUTOVER_STAGE_STABILITY_WINDOW=true`
1. `DI_EFFECT_CUTOVER_STAGE_STABILITY_REQUIRED_RUNS=5`
1. `DI_EFFECT_CUTOVER_STAGE_STABILITY_MAX_ALLOWED_DRIFT=0`
1. `DI_EFFECT_CUTOVER_STAGE_STABILITY_REQUIRE_OK_STATUS=true`
1. `DI_EFFECT_CUTOVER_STAGE_STABILITY_RUN_DAILY=false`
1. `DI_EFFECT_CUTOVER_STAGE_STABILITY_DAILY_EXIT_ON_DRIFT=false`
1. `DI_EFFECT_CUTOVER_STAGE_STABILITY_DAILY_INDEX=var/artifacts/work_tracking/daily_reconcile/switch_youtrack/index.ndjson`
1. `DI_EFFECT_CUTOVER_STAGE_STABILITY_OUTPUT_JSON=var/artifacts/work_tracking/stability_window/switch_youtrack/cutover_stage.json`

---

## 3. P3 文档深治执行规程

### 3.1 术语硬规则

1. “工具能力”与“仓库目录约定”必须分开写。
1. “OpenSpec 官方目录”与“本仓 `specs/changes/decisions`”必须明确映射关系，不得混称。
1. “CLI 调用路径”与“MCP/IDE 桥接路径”必须并列说明，且 CLI 是主路径。

### 3.2 批次化执行

每批次固定顺序：

1. 先改权威文档（blueprint + SSOT reference）。
1. 再改规划文档（planning/active）。
1. 最后运行 DocOS 与文档门禁，产出证据。

本批次最小门禁：

1. `python -m scripts.run.run_doc_checks_fast`
1. `python -m scripts.run.run_policy --mode fast --changed-only`

---

## 4. OpenSpec / SpecKit / SpecFact 实际调用面

### 4.1 OpenSpec（官方能力）

主路径是 CLI，本仓只做薄适配，不重写语义引擎：

```powershell
openspec --help
openspec init
openspec validate
```

如果本机没有全局命令，可走临时执行：

```powershell
npx --yes @fission-ai/openspec --help
```

### 4.2 SpecKit（官方能力）

SpecKit 的 `specify` 是 CLI 工具；`/speckit.*` 是 AI agent 交互层，不等价：

```powershell
uvx --from git+https://github.com/github/spec-kit.git specify --help
```

### 4.3 SpecFact（本仓适配能力）

本仓当前通过脚本消费 drift 报告契约，不依赖其内部私有字段：

```powershell
python -m scripts.maintenance.sync_specfact_drift_gitlab --help
```

---

## 5. 与 IDE 交互面的关系

1. PyCharm + AI Assistant、JetBrains Air、VS Code 都属于交互层。
1. 交互层触发的动作必须落回同一 CLI/MCP 契约，不允许各 IDE 自带一套语义。
1. 主控切换（YouTrack/GitLab）只能由策略配置驱动，不由 IDE 侧逻辑决定。

---

## 6. 退出条件

P2/P3 批次完成需同时满足：

1. 稳定窗口连续达标（`required_runs` 阈值满足且无漂移）。
1. 文档门禁全绿（DocOS + policy fast）。
1. 权威文档中不再出现“工具能力=目录约定=控制面语义”的混写。

---

## 7. P4 主控回切演练（一次执行正向+反向）

新增编排器：

- `python -m scripts.run.run_work_tracking_master_switch_drill`

默认链路：

1. forward：`primary -> secondary`
1. rollback：`secondary -> primary`
1. 每条链路都执行 `provider_status + dual_track_reconcile + state_mirror`

关键开关：

1. `--allow-drift/--exit-on-drift`
1. `--continue-on-failure/--fail-fast`
1. `--mirror-apply/--mirror-dry-run`
1. `--run-cutover-dry-run/--skip-cutover-dry-run`（可选 pre/post 绑定 `run_work_tracking_cutover_dry_run`）

推荐命令：

```powershell
python -m scripts.run.run_work_tracking_master_switch_drill `
  --primary-provider youtrack `
  --secondary-provider gitlab `
  --env-file .config/env/tools/.env.tools.local `
  --allow-drift `
  --continue-on-failure `
  --output-json var/artifacts/work_tracking/master_switch_drill/switch_youtrack.json
```

输出：

1. 汇总：`var/artifacts/work_tracking/master_switch_drill/switch_youtrack.json`
1. 子步骤报告：`var/artifacts/work_tracking/master_switch_drill/*.json`

策略门禁接入（可选）：

1. `DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH=true`
1. `DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_PRIMARY_PROVIDER=youtrack`
1. `DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_SECONDARY_PROVIDER=gitlab`
1. `DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_REQUIRE_READY=true`
1. `DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_ALLOW_DRIFT=true`
1. `DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_CONTINUE_ON_FAILURE=true`
1. `DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_RUN_CUTOVER_DRY_RUN=false`
1. `DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_ENV_FILE=.config/env/tools/.env.tools.local`
1. `DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_NO_ENV_FILE=false`
1. `DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_USE_MCP_AUTH_FALLBACK=true`
1. `DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH_OUTPUT_JSON=var/artifacts/work_tracking/master_switch_drill/switch_youtrack/policy.json`

阶段编排接入（可选）：

1. `DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH=true`
1. `DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_PRIMARY_PROVIDER=youtrack`
1. `DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_SECONDARY_PROVIDER=gitlab`
1. `DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_REQUIRE_READY=true`
1. `DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_ALLOW_DRIFT=true`
1. `DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_CONTINUE_ON_FAILURE=true`
1. `DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_RUN_CUTOVER_DRY_RUN=false`
1. `DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_ENV_FILE=.config/env/tools/.env.tools.local`
1. `DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_NO_ENV_FILE=false`
1. `DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_USE_MCP_AUTH_FALLBACK=true`
1. `DI_EFFECT_CUTOVER_STAGE_MASTER_SWITCH_OUTPUT_JSON=var/artifacts/work_tracking/master_switch_drill/switch_youtrack/cutover_stage.json`

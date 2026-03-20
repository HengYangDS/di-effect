# 07 执行状态与收敛结论

最后更新：2026-03-20

## 1. 终态结论

本蓝图执行面已完成从“手工拼接命令”到“触发式统一入口”的收敛：

1. 默认执行入口：`python -m scripts.run.run_problem_triggered_acceptance --trigger <type>`。
1. 触发类型固定为：`code_change`、`control_plane_risk`、`high_risk_or_regression`。
1. 旧的单脚本直连命令仅保留在历史证据文档中，不再作为当前执行指令。

---

## 2. 当前状态（完成态）

1. 阶段 1（触发式统一执行入口）：已完成。
1. 阶段 2（checkpoint/handoff 可恢复性硬化）：已完成。
1. P3（JetBrains Air macOS 实机验证）：`aborted_no_macos_host`（已冻结，不在当前窗口）。
1. 历史节奏型目标（周/月）：已冻结为证据文档，不再进入任务输入。

---

## 3. 核心实证（2026-03-20）

统一入口三类触发链路已实跑通过：

1. `stage1_stage2_live_smoke`（`code_change`）`status=pass`。
1. `stage1_stage2_live_control_plane_risk`（`control_plane_risk`）`status=pass`。
1. `stage1_stage2_live_high_risk`（`high_risk_or_regression`）`status=pass`。

证据路径：

1. `var/artifacts/autonomy/problem_triggered_acceptance/latest.json`
1. `var/artifacts/autonomy/problem_triggered_acceptance/index.ndjson`

---

## 4. 残留清理状态

1. 权威链路文档中“手工拼接命令作为默认入口”的残留：已清理。
1. 权威链路文档中“节奏型目标（周/月）作为执行输入”的残留：已清理。
1. 活跃变更面中的 legacy 术语残留：已清理（相关历史变更已从 `changes/active` 归档到 `changes/archive/2026-03`）。
1. 活跃 `specs/decisions` 中的 legacy 任务编排术语：已替换为中性“orchestration adapter”表述。
1. `run_agentic_workflow` trace 前缀已从 legacy 前缀收敛为 `agentic-*`。
1. 旧阶段执行细节与历史演练命令：保留在历史证据链路，只读，不反向影响当前执行。
1. 当前窗口无未完成迁移项，无新增观察期任务。

---

## 5. 统一执行与验收门

执行命令（唯一推荐入口）：

```powershell
python -m scripts.run.run_problem_triggered_acceptance --trigger <code_change|control_plane_risk|high_risk_or_regression>
```

必跑门禁：

1. `python -m scripts.run.run_doc_checks_fast`
1. `python -m scripts.run.run_policy --mode fast --changed-only`

---

## 6. 后续策略

1. 保持问题触发执行，不新增节奏型目标。
1. 若新增能力，先接入统一触发入口，再补证据与门禁。
1. 历史证据文档仅增补事实，不再承载当前规划。

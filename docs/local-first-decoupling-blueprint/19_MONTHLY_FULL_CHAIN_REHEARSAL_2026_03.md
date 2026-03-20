# 19 月度全链路演练记录（2026-03）

最后更新：2026-03-20

## 1. 执行范围

本批次按 Run Mode 月度要求执行四段链路：

1. daily snapshot（含 work-tracking ops-cycle + master-switch snapshot）
1. stability window（月度命名 run-id）
1. master switch drill（含 pre/post cutover bundle）
1. cutover stage rollout（8 stages）

---

## 2. 关键命令

```powershell
python -m scripts.run.run_daily_snapshots `
  --snapshot-id monthly_20260320 `
  --include-work-tracking-ops-cycle `
  --work-tracking-run-master-switch-snapshot `
  --skip-golden-path `
  --continue-on-failure `
  --verbose-output
```

```powershell
python -m scripts.run.run_work_tracking_stability_window `
  --run-id monthly_20260320_full `
  --run-daily-reconcile `
  --required-runs 5 `
  --max-allowed-drift 0 `
  --require-ok-status `
  --output-json var/artifacts/work_tracking/stability_window/monthly_20260320.full.json `
  --archive-dir var/artifacts/work_tracking/stability_window/archive `
  --report-index-file var/artifacts/work_tracking/stability_window/index.ndjson
```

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
  --output-json var/artifacts/work_tracking/master_switch_drill/monthly_20260320.full.json `
  --artifact-dir var/artifacts/work_tracking/master_switch_drill/runs/monthly_20260320_full
```

```powershell
python -m scripts.maintenance.run_cutover_stage_rollout `
  --fast `
  --keep-going `
  --capture-checkpoints `
  --report-path var/artifacts/autonomy/cutover_stage_rollout_report.monthly_20260320.full.json
```

---

## 3. 结果摘要

1. daily snapshot：通过（首次因 quality tooling inventory 过期触发失败，已修复后重跑通过）。
1. ops-cycle：`status=pass`，`failed_count=0`。
1. stability window：`status=pass`，`evaluated_runs=5`，`peak_drift=0`。
1. master switch drill：`status=pass`，`failed_count=0`。
1. cutover stage rollout：`ok=true`，`failed_stages=0`（8 stages）。

---

## 4. 证据路径

1. `var/artifacts/work_tracking/ops_cycle/latest.json`
1. `var/artifacts/work_tracking/stability_window/monthly_20260320.full.json`
1. `var/artifacts/work_tracking/master_switch_drill/monthly_20260320.full.json`
1. `var/artifacts/autonomy/cutover_stage_rollout_report.monthly_20260320.full.json`
1. `var/artifacts/work_tracking/master_switch_drill/runs/monthly_20260320_full/`

---

## 5. 问题与修复

问题：

1. 首次 `run_daily_snapshots` 在 policy full 中命中
   `quality_tooling_inventory` artifacts 过期。

修复：

1. 执行 `python scripts/generate/generate_quality_tool_inventory.py`。
1. 重跑 `run_daily_snapshots` 后通过。

---

## 6. 结论

2026-03 月度全链路演练结果为 `green`，可继续按 Run Mode 周期化执行。

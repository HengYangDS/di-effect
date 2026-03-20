# 18 周报模板（Run Mode）

最后更新：2026-03-20

> 使用说明：每周复制本模板，文件名建议
> `weekly_run_mode_report_YYYY_MM_DD.md`。

## 1. 周报摘要

1. 周期：`<start_date> ~ <end_date>`
1. 总体状态：`green / yellow / red`
1. 关键结论：`<一句话>`

---

## 2. 指标摘要

| 指标                       | 本周结果  | SLO     | 结论        |
| -------------------------- | --------- | ------- | ----------- |
| ops-cycle 通过率           | `<value>` | `>=99%` | `pass/fail` |
| stability peak drift       | `<value>` | `0`     | `pass/fail` |
| master-switch failed_count | `<value>` | `0`     | `pass/fail` |
| cutover failed_stages      | `<value>` | `0`     | `pass/fail` |
| doc/policy fast gate       | `<value>` | `100%`  | `pass/fail` |

---

## 3. 本周执行记录

1. daily snapshots：`<count>` 次，失败 `<count>` 次。
1. stability window：`<count>` 次，失败 `<count>` 次。
1. master switch drill：`<count>` 次，失败 `<count>` 次。
1. cutover stage rollout：`<count>` 次，失败 `<count>` 次。

---

## 4. 异常与处置

| 日期           | 等级       | 现象        | 根因           | 处置       | 状态          |
| -------------- | ---------- | ----------- | -------------- | ---------- | ------------- |
| `<yyyy-mm-dd>` | `P0/P1/P2` | `<symptom>` | `<root cause>` | `<action>` | `open/closed` |

---

## 5. 证据索引

1. ops-cycle latest：`<path>`
1. stability-window report：`<path>`
1. master-switch report：`<path>`
1. cutover-stage report：`<path>`
1. checkpoint/handoff：`<path>`

---

## 6. 下周计划

1. `<plan_1>`
1. `<plan_2>`
1. `<plan_3>`

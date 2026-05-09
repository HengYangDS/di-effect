# DolphinScheduler Tooling

Purpose: local DolphinScheduler stack plus package-owned workflow operations.

Registry posture: `exploratory` tier, `manual` proof lane, opt-in only.

---

## Files

- Compose: [`docker-compose.dolphinscheduler.yml`](docker-compose.dolphinscheduler.yml)

---

## Start

```bash
di-effect tools stacks up dolphinscheduler
```

Bootstrap only:

```bash
di-effect tools dolphinscheduler bootstrap-admin
```

Quant-daily projection operations:

```bash
di-effect tools dolphinscheduler quant-daily export
di-effect tools dolphinscheduler quant-daily register
```

---

## Stop

```bash
di-effect tools stacks down dolphinscheduler
```

---

## State

- `var/tools/dolphinscheduler/`

---

## Notes

- Keep this stack exploratory until repeated proof exists across real repo workflows.
- Bootstrap implementation lives in `di_effect_tooling.tools.dolphinscheduler.admin.bootstrap`; the
  public command remains `di-effect tools dolphinscheduler bootstrap-admin`.
- Quant-daily command implementations live under
  `di_effect_tooling.tools.dolphinscheduler.workflows.quant_daily`.
- DolphinScheduler workflow operations should build through
  `di_effect_orchestration.platforms.dolphinscheduler.DolphinSchedulerAdapter`, so process
  definitions and API payloads stay consistent with the canonical orchestration compilation plan.

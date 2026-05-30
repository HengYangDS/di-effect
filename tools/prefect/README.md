# Prefect Tooling

Purpose: local Prefect stack for flow orchestration experiments and worker validation.

Registry posture: `extended` tier, `manual` proof lane, opt-in only.

---

## Files

- Compose: [`docker-compose.prefect.yml`](docker-compose.prefect.yml)
- Flow owner: `../../packages/di-effect-tooling/src/di_effect_tooling/tools/prefect/workflows`
  `quant_daily/flow.py` ([implementation][implementation-quant-daily-flow])
- Container runtime commands: `di-effect tools prefect server`, `di-effect tools prefect worker`

---

## Start

```bash
di-effect tools stacks up prefect
```

---

## Stop

```bash
di-effect tools stacks down prefect
```

Run quant-daily projection:

```bash
di-effect tools prefect quant-daily run
```

---

## State

- `var/tools/prefect/`

---

## Notes

- Use this stack for Prefect-specific validation only; it is not part of the default repository
  proof lane.
- Prefect flow surfaces are package-owned under `di_effect_tooling.tools.prefect.workflows`;
  `tools/prefect/` owns only stack/runtime files, not Python forwarding shims.
- Command behavior lives under `di_effect_tooling.tools.prefect.workflows.quant_daily`; no Python
  command or forwarding shim is kept under `tools/prefect/`.

[implementation-quant-daily-flow]: ../../packages/di-effect-tooling/src/di_effect_tooling/tools/prefect/workflows/quant_daily/flow.py

# Dagster Tooling

Purpose: local Dagster stack for asset and repository experiments.

Registry posture: `extended` tier, `manual` proof lane, opt-in only.

---

## Files

- Compose: [`docker-compose.dagster.yml`](docker-compose.dagster.yml)
- Runtime config: [`dagster.yaml`](dagster.yaml), [`workspace.yaml`](workspace.yaml)
- Container exec command: `di-effect tools dagster exec -- <dagster command>`
- Repository module:
  [`di_effect_tooling.tools.dagster.workflows.repository`][implementation-dagster-repository]

---

## Start

```bash
di-effect tools stacks up dagster
```

---

## Stop

```bash
di-effect tools stacks down dagster
```

---

## State

- `var/tools/dagster/`

---

## Notes

- Keep Dagster-specific validation explicit; this stack is tracked but not part of the default proof
  lane.
- Repository objects under `di_effect_tooling.tools.dagster.workflows` should be projected through
  `di_effect_orchestration.platforms.dagster.DagsterAdapter`, so Dagster jobs or `Definitions`
  remain projections of the canonical orchestration compilation plan instead of tool-local graph
  compilers.

[implementation-dagster-repository]: ../../packages/di-effect-tooling/src/di_effect_tooling/tools/dagster/workflows/repository.py

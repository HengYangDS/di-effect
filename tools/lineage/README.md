# Lineage Tooling

Purpose: local Marquez and OpenLineage surface for lineage validation.

Registry posture: `extended` tier, `manual` proof lane, opt-in only.

---

## Files

- Compose: [`docker-compose.marquez.yml`](docker-compose.marquez.yml)
- Runtime config: [`marquez.yml`](marquez.yml)
- Emitter command: `di-effect tools lineage emit-openlineage`

---

## Start

```bash
di-effect tools stacks up lineage
```

---

## Stop

```bash
di-effect tools stacks down lineage
```

---

## Emit Sample Event

```bash
di-effect tools lineage emit-openlineage
```

---

## State

- `var/tools/lineage/`

---

## Notes

- Use this stack for lineage-specific checks and demos; it is intentionally outside the default
  proof lane.

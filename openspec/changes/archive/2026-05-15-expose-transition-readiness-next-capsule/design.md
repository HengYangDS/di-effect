# Design: expose-transition-readiness-next-capsule

---

## Context

Documentation evidence:

- `openspec/specs/agent-surface-contracts/spec.md` requires agent-facing context to stay bounded and
  to reference deeper context by artifact or command rather than embedding full transcripts.
- `openspec/specs/kernel/spec.md` now requires a read-only readiness projection over dual-rail
  packs, support gaps, unsupported actions, and next implementation slices.

Code evidence:

- `di_effect_tooling.repo.transition_packs.readiness.projection` already owns the readiness payload
  and next-slice list.
- `di_effect_tooling.repo.transition_packs.readiness.cli` already exposes the read-only command
  plane surface.
- `di_effect_tooling.repo.autonomy.longrun.views` and transition workcell capsules establish the
  local pattern: full payloads remain available, while agent continuation uses compact capsule
  views.

---

## Decisions

- Extend the readiness projection module rather than adding a second next-slice registry.
- Add `transition_readiness_capsule_payload()` and summary lines as derived views over the existing
  readiness payload.
- Select a slice by explicit `--slice` first, then by `--rail`, then by the default readiness order.
- Keep unknown slice selection visible as a warning capsule so machine callers can inspect the
  failed selection without parsing stderr.
- Include validation commands as strings, not executable hooks. The capsule remains read-only.

---

## Validation Plan

- Unit-test the capsule payload and summary.
- Unit-test CLI JSON capsule output and unknown-slice non-zero status.
- Re-run focused transition readiness tests, ruff, runtime-floor, OpenSpec validation, and CLI
  smoke/config.

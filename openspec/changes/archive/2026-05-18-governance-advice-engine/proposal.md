# Proposal: Governance Advice Engine

---

## Why

The governance adapter membrane now has a first-class advice producer role, but the concrete local
filesystem runtime still wires scanner, proof, evidence, Chronicle, and projection only. That means
`repo governance external-run --filesystem-runtime` can expose an advice field in payloads while
never producing a real advice artifact.

This leaves the external governance path less useful for humans and agents: they can inspect
evidence refs, but there is no bounded local recommendation artifact that states what was observed,
what evidence was considered, and which actions remain unsupported.

---

## What Changes

In scope:

- Add a built-in `FilesystemAdviceProducer` that writes deterministic bounded JSON advice
  artifacts.
- Wire the external governance filesystem runtime to inject that advice producer explicitly.
- Project advice refs through filesystem runtime tests, external CLI JSON, and compact summary
  output.
- Keep advice strictly non-mutating: no provider execution, provider persistence, mutation,
  rollback, block mode, or auto mode.
- Update provider-boundary and kernel specs so filesystem advice artifacts are part of the explicit
  observe/advise local runtime closure.

Out of scope:

- AI/model-generated recommendations.
- Provider execution, provider persistence, mutation, rollback, block mode, or auto mode.
- Changing the existing adapter protocol invocation contract.
- Publishing to remote submit branches.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `provider-boundaries`: subject=filesystem-governance-advice; reuse=extend; change=filesystem
  governance advice producer MUST write bounded advice artifacts and keep advice separate from
  provider execution or mutation; facet:surface=schema,cli; facet:consumer=agent,human;
  facet:authority=repo-local
- `kernel`: subject=external-governance-runtime; reuse=extend; change=external filesystem runtime
  MUST include advice production when explicitly requested and represent advice through refs and
  runtime flags; facet:surface=cli,schema; facet:consumer=agent,human; facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - `packages/di-effect-governance/src/di_effect_governance/kernel/adapters/filesystem/observe.py`
  - `packages/di-effect-governance/src/di_effect_governance/kernel/external/cli.py`
  - `packages/di-effect-governance/src/di_effect_governance/kernel/external/payloads.py`
  - `tests/unit/di_effect_governance/test_runtime_filesystem_adapters.py`
  - `tests/unit/di_effect_governance/test_external_cli.py`

- Interfaces, migrations, or operational risks:

  - The CLI only produces advice artifacts when `--filesystem-runtime` is explicitly requested.
  - Advice payloads are bounded JSON records and refs only; no large evidence bodies are embedded.
  - The change is additive for absent adapters and preserves planning-only behavior.

# Proposal: env-bootstrap-config-noop-removal

---

## Why

The public `di-effect env` command plane owns shared `--config`, `--config-section`, and
`--log-json` behavior, but the internal bootstrap-safe host-env and requirements control kernels
still accepted those options as no-op compatibility inputs.

Those internal kernels are implementation details behind the public command plane. Continuing to
accept ignored shared config controls preserves a historical invocation surface as active behavior
and makes it harder for governance checks to distinguish real config wiring from compatibility
residue.

---

## What Changes

In scope:

- Remove no-op `--config`, `--config-section`, and `--log-json` parsing from the internal
  host-env control kernel.
- Remove no-op `--config`, `--config-section`, and `--log-json` parsing from the internal
  requirements control kernel.
- Prove those internal kernels reject the retired no-op options and do not advertise them in help.
- Extend residue-boundary to reject active bootstrap config no-op markers.

Out of scope:

- Removing real shared config controls from public Cyclopts command-plane surfaces.
- Rewriting archived OpenSpec history that records the earlier compatibility decision.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=env-bootstrap-control-kernels; reuse=extend; change=internal host-env and
  requirements control kernels reject shared config/logging controls instead of accepting retired
  no-op compatibility flags; facet:surface=cli; facet:lifecycle=validation
- `proof-baseline`: subject=active-residue-boundary; reuse=extend; change=residue-boundary rejects
  active bootstrap config no-op markers; facet:surface=quality; facet:consumer=agent

---

## Impact

- Affected code:

  - `di_effect_tooling.repo.host_env.control`
  - `di_effect_tooling.repo.requirements.control`
  - residue-boundary governance proof
  - focused bootstrap entrypoint and residue-boundary tests

- Validation:

  - focused env entrypoint and requirements CLI tests
  - residue-boundary governance proof
  - OpenSpec validation and archive layout checks

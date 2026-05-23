# Harden Var Layout Normalization

## Summary

Align `di-effect repo normalize layout-state-var --apply` with the `Check var layout` policy gate so
reported `var/` residue can be remediated through the command named by the failure hint.

## Why

- The var-layout policy gate can report unregistered `var/reports/*`, `var/artifacts/*`, and
  `var/evidence/*` entries.
- The normalizer previously handled only top-level unknown roots, `var/venv`, and unregistered
  `var/tools/*` subjects.
- That split meant the prescribed repair command could say no work was needed while the policy gate
  still blocked push.

## What Changes

- Extend var-layout normalization to quarantine unregistered report, artifact, and evidence root
  entries under `var/tmp/noncanonical/`.
- Keep registered buckets untouched.
- Add regression tests proving reports, artifacts, evidence, tools, and canonical-name files are
  normalized consistently with the policy check.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=var-layout-normalization-parity; reuse=extend; change=var-layout repair
  commands cover the residue classes reported by the var-layout policy gate;
  facet:lifecycle=validation; facet:surface=cli,schema

## Impact

- Maintainers can run the normalization command named in the policy failure hint to repair local
  `var/` residue.
- No tracked repository outputs or CI semantics change.

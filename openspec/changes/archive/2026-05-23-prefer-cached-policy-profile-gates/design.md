# Design

## Decision

Quality-gate guidance should treat named policy profiles as the default command surface:

- `fast-cached` is the normal changed-scope validation path.
- `full-cached` is the normal hardened full-policy path.
- raw `--mode fast` and `--mode full` remain valid fallback surfaces when diagnosing profile
  resolution, cache behavior, or command-plane drift.

## Rationale

The policy profile file is the SSOT for runtime cache environment and policy-mode composition. A
skill that points agents at raw modes first duplicates that composition in prose and makes the
workflow slower by default. Keeping the profile name in the skill preserves the command-plane
contract while letting the runtime own the actual gate list and cache variables.

## Non-Goals

- Do not change policy profile definitions.
- Do not promote `ty`, Pyrefly, or any other advisory static checker to blocking status.
- Do not merge local quality-gate triage with remote CI runtime parity diagnosis.

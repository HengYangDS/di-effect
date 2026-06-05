# Proposal: terminal-contract-text-boundary

---

## Why

Terminal architecture contract checks scan active documentation for framework overclaims. That scan
must stay within the repository text IO boundary so architecture proof helpers do not reintroduce
direct file-reading idioms rejected by the shared quality policy.

---

## What Changes

In scope:

- Replace direct `Path.read_text(...).splitlines()` usage in terminal architecture overclaim
  scanning with canonical text IO.
- Capture the terminal contract text-boundary rule in the IR governance spec.

Out of scope:

- Changing terminal architecture records.
- Changing selected framework support statuses.
- Changing overclaim detection semantics.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

None.

### Modified Capabilities

- `ir-governance`: subject=terminal-contract-text-boundary; reuse=extend; change=terminal
  architecture contract overclaim scanning uses canonical repository text IO;
  facet:surface=docs,schema; facet:consumer=agent

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/terminal_contract.py
    ```

  - `openspec/specs/ir-governance/spec.md`

- Interfaces, migrations, or operational risks:

  - Internal helper implementation repair only.
  - No public command or schema change.

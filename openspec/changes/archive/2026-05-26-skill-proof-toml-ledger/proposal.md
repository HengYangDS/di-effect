# Proposal: Skill Proof TOML Ledger

---

## Why

`.config/tooling/repo/skill_proofs.yaml` was a repo-authored proof ledger, not an external
tool-mandated YAML surface. That conflicts with the repository format-selection rule: human-authored
configuration and policy belongs in TOML; YAML is reserved for tool-bound surfaces.

Keeping YAML would require extra parser restrictions for anchors, aliases, merge keys, duplicate
keys, and implicit scalar coercion. That would add a small private YAML dialect to protect a format
choice that the repository's higher-level policy already rejects. The lower-entropy fix is to make
the proof ledger TOML and make the retired YAML path fail format selection if it returns.

---

## What Changes

In scope:

- Move the single skill-proof ledger from `.config/tooling/repo/skill_proofs.yaml` to
  `.config/tooling/repo/skill_proofs.toml`.
- Load skill proofs through the canonical TOML helper.
- Update active skill, activation-contract, OpenSpec, and test references.
- Add an exact format-selection reject for the retired YAML path.

Out of scope:

- Changing skill proof semantics.
- Splitting proof suites across per-skill files.
- Introducing an external eval runner or policy language.
- Rewriting historical archived OpenSpec text that only records old paths as history.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-proof-ledger-format; reuse=extend; change=skill proof
  ledger uses TOML as the human-authored proof SSOT and rejects the retired YAML path;
  facet:surface=skills,cli
- `proof-baseline`: subject=format-selection; reuse=extend; change=format selection can reject exact
  retired paths even when their extension remains valid elsewhere; facet:surface=cli,docs

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/skill_proofs.toml`
  - `.config/tooling/repo/format_selection.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_proof/proofs.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_proof/contract.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/format/policy/checks.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/format/policy/state.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/format/selection.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/format/selection.py`
  - `docs/guides/reference/format-selection-guide.md`
  - focused skill-proof and format-selection tests

- Interfaces, migrations, or operational risks:

  - No CLI option changes.
  - The proof ledger path changes; active docs and activation contracts must point to the TOML path.
  - Old `.config/tooling/repo/skill_proofs.yaml` is explicitly rejected by format selection.

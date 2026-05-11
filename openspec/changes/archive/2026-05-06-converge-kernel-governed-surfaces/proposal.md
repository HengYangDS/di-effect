# Proposal: converge-kernel-governed-surfaces

---

## Why

`task/kernel-convergence` is still carrying kernel residue on governed package command and test
surfaces. The recurring failures are not independent feature gaps; they come from the same drift
pattern: forwarding `__init__` shells, command-local default coupling, direct fixture writes that
bypass canonical helpers, and governed command/tests that stop short of the package-owned owner.

That drift keeps the branch noisy under policy-fast validation and makes the remaining failures look
larger than they are. The branch needs one explicit kernel change that says these governed surfaces
must converge on concrete package owners instead of continuing to repair residue one gate at a time.

---

## What Changes

In scope:

- converge governed package, script, and test surfaces on concrete package-owned helpers instead of
  forwarding shells or script-to-script default imports
- keep automation defaults, artifact paths, and mapping-helper usage aligned with tracked profile
  and helper contracts
- add the OpenSpec delta and validation assets required to treat this kernel-convergence slice as
  one explicit change instead of branch-local residue

Out of scope:

- mass-refactoring every remaining kernel residue outside the active convergence slice
- introducing a new capability or weakening existing proof/policy gates to hide residue

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=kernel-governed-surfaces; reuse=extend; change=kernel convergence requires
  boundary-only package roots, package-owned shared runtime helpers, tracked automation-profile
  loaders, and canonical test/config helper usage across governed package, script, and test surfaces
  so forwarding residue does not remain as active repository truth; facet:authority=repo-local;
  facet:lifecycle=implementation,validation; facet:surface=cli,docs
- `proof-lane-execution`: subject=retired-universal-gate-command-surface; reuse=extend; change=proof
  execution must run through registered command-plane tools and explicit changed-scope sources
  rather than requiring the retired universal-gate command/report surfaces;
  facet:authority=repo-local; facet:lifecycle=validation; facet:surface=cli,docs
- `control-plane-coordination`: subject=collaboration-profile-command-plane-guards; reuse=extend;
  change=shared-worktree collaboration profiles must preserve registered command-plane pre-commit
  checks instead of the retired universal-gate entrypoint; facet:authority=repo-local;
  facet:lifecycle=runtime,validation; facet:surface=cli,docs

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/diff_validation.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/commands/maintenance/autonomy/rollout/validation.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/single_agent/__main__.py
    ```

  - `tests/unit/di_effect_tooling/repo/runtime/bootstrap/test_entrypoint.py`
  - Path:

    ```text
    tests/unit/packages/di-effect-tooling/src/di_effect_tooling/repo/commands/maintenance/autonomy/rollout/convergence/diff_validation/test_runtime.py
    ```

  - Path:

    ```text
    tests/unit/packages/di-effect-tooling/src/di_effect_tooling/repo/commands/maintenance/autonomy/runtime/single_agent/test_entrypoint.py
    ```

  - `docs/_meta/catalog.json`
  - `openspec/changes/converge-kernel-governed-surfaces/specs/kernel/spec.md`
  - Path:

    ```text
    openspec/changes/converge-kernel-governed-surfaces/specs/proof-lane-execution/spec.md
    ```

  - Path:

    ```text
    openspec/changes/converge-kernel-governed-surfaces/specs/control-plane-coordination/spec.md
    ```

  - `openspec/specs/kernel/spec.md`
  - `openspec/specs/proof-lane-execution/spec.md`
  - `openspec/specs/control-plane-coordination/spec.md`
  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_registry_catalog.py`

- Interfaces, migrations, or operational risks:

  - governed scripts keep the repo-local action-profile loader shape because policy contracts depend
    on that script-visible structure; only the reusable compatibility/default resolution moves into
    package-owned helpers
  - proof and collaboration specs now treat universal-gate command/report IDs as retired registry
    residue; current proof execution must use registered command-plane checks and explicit
    changed-scope governance facts
  - changed-only validation now depends on the local manifest explicitly carrying this change's
    OpenSpec and convergence files, so the manifest must stay synchronized during the branch

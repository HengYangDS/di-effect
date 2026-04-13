# Proposal: Make Install Requirements Self-Hosting

______________________________________________________________________

## Why

`python -m scripts.env.install_requirements` declares itself as a stdlib-only bootstrap-safe
entrypoint, but the module still imports the shared CLI config/runtime layer on import. In a clean
interpreter that has not installed optional runtime packages yet, the command fails before it can
even resolve `.config/requirements/requirements-dev.lock`.

That is the same dependency inversion as the earlier bootstrap command leak: a foundational setup
entrypoint is depending on richer runtime surfaces that only make sense after setup is complete.
Because `install_requirements.py` is used from local shell, CI, Docker bootstrap, and host-env
management, it needs to keep working from a bare checkout.

______________________________________________________________________

## What Changes

In scope:

- Rewrite `scripts.env.install_requirements` to use stdlib argument parsing only.
- Keep requirements resolution and installer execution delegated to
  `di_effect_tooling.repo.requirements_management`, which is already bootstrap-safe.
- Retire compatibility-only script helper surfaces once no tracked caller depends on them, and move
  requirements path / command coverage to the package owner.
- Preserve the documented operational flags and compatibility-only acceptance for legacy `--config`,
  `--config-section`, and `--log-json`.
- Add regression tests proving the command runs when CLI runtime imports are blocked.
- Record the behavior under the `kernel` capability and note the runtime change in the unreleased
  changelog.

Out of scope:

- Replacing the underlying requirements management logic.
- Reworking host-env orchestration in `manage_host_env.py`.
- Broad CLI framework redesign beyond this entrypoint.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: change=repo kernel MUST keep requirements installation entrypoints self-hosting so clean
  interpreters can resolve and install lockfile-backed requirements without importing the CLI
  runtime layer first; subject=requirements-install-self-hosting; reuse=reuse;
  facet:lifecycle=runtime; facet:surface=cli; facet:consumer=agent,human;
  facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - `scripts/env/install_requirements.py`
  - `tests/unit/di_effect_tooling/test_requirements_management.py`
  - `tests/unit/scripts/test_install_requirements.py`
  - `docs/operations/release/CHANGELOG.md`

- Interfaces, migrations, or operational risks:

  - Documented operational flags remain intact.
  - The entrypoint keeps reusing canonical requirements-management helpers instead of re-encoding
    install command logic in a second place.

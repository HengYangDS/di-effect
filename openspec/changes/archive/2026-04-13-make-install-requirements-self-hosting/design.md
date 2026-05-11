# Design: Make Install Requirements Self-Hosting

---

## Context

Unlike the retired `bootstrap_env.py` residue, `install_requirements.py` already has a clean
package-level owner for its real logic: `di_effect_tooling.repo.requirements_management`. The
entrypoint problem lives only in the outer shell, where Typer and the shared CLI config/runtime
wrappers are imported before any requirements path is resolved.

That means this slice can be simpler than the previous bootstrap fix:

- keep reusing the canonical requirements-management module
- remove only the non-bootstrap-safe CLI wrapper layer
- preserve the operational interface

---

## Goals / Non-Goals

**Goals:**

- Make the bootstrap-safe requirements shell behind `di-effect env install` runnable in a bare
  interpreter.
- Preserve lock-first requirements resolution and installer behavior.
- Prove the entrypoint no longer depends on `di_effect_tooling.cli`, `click`, or `typer`.

**Non-Goals:**

- Duplicate requirements-management logic inside the script.
- Redesign `requirements_management.py`.
- Rewrite `manage_host_env.py` in the same slice.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - active change artifacts under `openspec/changes/make-install-requirements-self-hosting/`
  - `openspec validate --changes`

- Repo-local extensions retained:

  - `di_effect_tooling.repo.requirements_management` stays the canonical owner for requirements
    resolution and installation logic
  - the bootstrap-safe requirements shell remains the repo-local wrapper behind the canonical
    `di-effect env install` surface

- Rejected parallel workflow:

  - Copy the logic from `requirements_management.py` into

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/requirements/runtime/installation.py
    ```

    This was rejected because the package-level implementation is already bootstrap-safe and
    canonical.

- Simplest stable owner model:

  - `kernel` still owns the dependency direction and bootstrap safety contract for repo-level
    entrypoints.

---

## Decisions

- Replace Typer-based parsing with stdlib `argparse`.
- Keep `run_cli(...)` as a compatibility-preserving Python surface for direct callers and tests.
- Treat `--config`, `--config-section`, and `--log-json` as compatibility-only no-ops so historical
  invocations do not fail while bootstrap stays independent of the shared CLI runtime.
- Remove compatibility-only script helpers once no tracked caller depends on them, and keep
  requirements resolution / command-construction coverage at the package owner instead of at the CLI
  shell.
- Add a subprocess regression test that blocks `di_effect_tooling.cli`, `click`, and `typer`
  imports, then verifies the script still resolves the canonical dev requirements path.

---

## Risks / Trade-offs

- Risk: the entrypoint no longer participates in the full shared CLI config wrapper contract.
  Mitigation: keep the documented operational flags stable and accept compatibility flags without
  failing.
- Risk: some future maintainer might reintroduce CLI runtime imports at module import time.
  Mitigation: keep the blocked-import subprocess regression test.

---

## Migration Plan

- Rewrite the bootstrap-safe requirements shell behind `di-effect env install` to stdlib parsing.
- Preserve delegation to `requirements_management`.
- Add focused unit and subprocess regression coverage.
- Validate OpenSpec artifacts, targeted pytest coverage, and direct bare-interpreter execution.

---

## Open Questions

- Whether `manage_host_env.py` should adopt the same bootstrap-safe parser boundary. That is
  intentionally deferred.

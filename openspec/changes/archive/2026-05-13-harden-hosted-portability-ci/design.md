# Design: Harden Hosted Portability CI

---

## Context

Hosted GitLab CI has advanced past the architecture lane and now fails in the Python portability
matrix across all supported interpreters. The failures are not one product regression:
runtime-floor/py37/py38 fail during command-plane startup, py39 fails dependency resolution, and
py310+ fail tests that assume Node/npx or scan runtime artifact directories.

The repo already owns the relevant surfaces: GitLab templates, dev requirements SSOT, compatibility
runtime helpers, command-plane planning helpers, and CI drift skill guidance. No new workflow owner
is needed.

---

## Goals / Non-Goals

**Goals:**

- Make hosted portability lanes prove package/test compatibility instead of host-only dev tooling.
- Keep startup imports runtime floor safe through the approved `removed runtime package` boundary.
- Prevent pure command planning from requiring unavailable external executables.
- Add tests that reproduce the hosted drift locally before remote publication.

**Non-Goals:**

- Retire runtime floor support or add another compatibility surface.
- Replace GitLab local or GitHub act with a new emulator workflow.
- Broaden CI publication rules for local-only branch classes.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`, `openspec instructions`, `openspec validate`, and archive semantics.

- Repo-local extensions retained:

  - `di-effect repo openspec official ...` passthrough for official CLI execution.
  - Repo-local GitLab/act emulator commands and proof-lane skill guidance.

- Rejected parallel workflow:

  - Adding a separate CI workaround script was rejected because the existing command plane and CI
    templates already own bootstrap, changed-scope, and proof-lane behavior.

---

## Decisions

- Extend existing proof lanes: the hosted portability matrix remains the proof surface, but its
  bootstrap must be version-aware and its tests must not depend on host-only tools while merely
  constructing commands.
- Extend runtime readiness: `dev-toolchain` checks will evaluate only tools that the active
  interpreter can install from the SSOT requirements markers.
- Keep compatibility fixes in `removed runtime package`: runtime-floor `dataclass_transform` and
  py37/py38 `collections.abc` generic behavior are compatibility-boundary concerns, not caller
  shims.
- Make command builders pure where possible: a command-planning test should not exit because Node is
  absent; executable absence remains a runtime failure for the docs proof lane.
- Treat warnings as bootstrap evidence: repo-owned warnings from pip, uv, copied git metadata,
  fallback interpreters, and missing cache/artifact paths must either be eliminated in the shared
  bootstrap or explicitly classified after the emulator lane passes.
- Keep legacy-host fallbacks mechanism-level: import-time policy consumers can run before lazy
  module fallback behavior is available, old Git can lack `git apply --allow-empty`, and stale
  worktree paths can be omitted from Git's `prunable` metadata. Shared helpers must normalize those
  host differences before closeout logic or tests consume them.
- Keep hosted test-stage gates single-purpose: full tests can produce coverage reports, but the
  global coverage fail-under belongs to a dedicated coverage owner rather than the default hosted
  test job.
- Isolate optional dependency tracks: versioned-pydantic/versioned-pydantic lockfiles must be
  installed in disposable smoke venvs together with the repo runtime packages under test, checked
  with `pip check`, and proven with focused runtime compatibility tests instead of mutating the
  interpreter that invokes `di-effect`.
- Treat optional profile Python markers as CI contract: when a profile is unsupported on the
  hosted-smoke interpreter, the package optional-dependency SSOT, generated manifest, and lockfile
  must agree so CI fails on metadata drift instead of falling into native source builds.
- Fail closed on optional-smoke warnings: run the focused pytest proof with third-party plugin
  autoload disabled, repo-required pytest plugins explicitly loaded, entry-point-based
  `required_plugins` checks cleared for the isolated smoke, warnings-as-errors enabled, and narrowly
  allowlist only classified third-party governance-profile warnings so new warnings remain
  gate-visible without optional dependency pytest plugins expanding the proof surface.

---

## Risks / Trade-offs

- Version-aware dev-toolchain checks could hide a missing modern tool on legacy interpreters:
  mitigate by keeping py310+ lanes strict for host dev tools and validating hosted docs/policy
  lanes.
- Returning nominal npx commands when Node is absent makes planning deterministic but shifts missing
  executable failure to execution: mitigate through docs job/emulator validation and explicit skill
  warning guidance.
- Full portability matrix emulation is slower than focused tests: mitigate by running focused tests
  first, then the GitLab local portability job before closeout.
- Filtering known legacy pip root warnings could mask a real pip failure if implemented as a broad
  pipe: mitigate by wrapping `pip install`, preserving the original exit code, and filtering only
  the exact root-user warning line when `--root-user-action=ignore` is unavailable.
- Isolated optional smoke venvs add setup time to pydantic lanes: mitigate by running focused
  compatibility selectors and using the default full-test lane as the single full-suite owner.

---

## Migration Plan

- Patch compatibility runtime helpers and add focused unit tests.
- Patch requirements SSOT and regenerate `requirements-dev.txt`.
- Patch dev-toolchain readiness to use interpreter-aware tool requirements.
- Patch command planning, Typer context signatures, and tests exposed by hosted matrix jobs.
- Validate focused tests, GitLab local portability/fast jobs, GitHub act, and OpenSpec/skill gates.
- Validate hosted-template GitLab local `tests`, `tests-versioned-pydantic`, and
  `tests-versioned-pydantic` jobs when remote failures land in the hosted test stage.
- Archive the OpenSpec change during local closeout.

---

## Open Questions

- None.

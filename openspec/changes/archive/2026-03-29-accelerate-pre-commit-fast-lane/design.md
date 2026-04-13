# Design: Accelerate Pre-Commit Fast Lane

______________________________________________________________________

## Context

Hook telemetry shows that recent local commits spent roughly 170 seconds in the
`pre-commit` hook stage when one autofix caused the full staged set to rerun. A direct
reproduction of the same file-scoped command on the affected 64-file batch showed about
84 to 89 seconds of wall time inside the Docker-backed `pre-commit` path, while the same
fast-lane command on the host toolchain completed in about 6.8 seconds. The dominant cost
therefore sits in Docker-backed `pre-commit` orchestration on this Windows host rather than
in the repo-local checks themselves.

Follow-up profiling on a representative 9-file batch isolated two concrete costs:

- Docker bind-mounted git metadata probes are catastrophically slow on this Windows host:
  repeated repository diff/status calls inside the container cost tens of seconds even when
  the actual hook payloads are fast.
- Repeated Python cold starts over the same bind-mounted worktree inflate repo-local gate
  startup; importing `scripts.checks.check_module_layout` in the container takes about 2.4
  seconds before the check does useful work.

That evidence means the remaining optimization target is not the correctness logic of the
fast lane, but the amount of orchestration and whole-repo filesystem probing done around
that logic.

The repository already separates default fast-lane behavior from heavy enforcement through
environment toggles. This change extends that model instead of weakening proof coverage.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Remove avoidable duplicate work from autofix retries in `.githooks/pre-commit`.
- Prefer the host toolchain for the default fast lane when it is locally available.
- Keep the canonical full pre-commit surface and Docker fallback available for heavy or
  doc-heavy enforcement.
- Keep the Docker fast lane on the tracked fast config and remove repository-wide diff
  probes from the default fast-lane execution path.
- Shorten the default local commit path without bypassing repo-local proof semantics.

**Non-Goals:**

- Replacing `pre-commit` as the canonical full lint and hygiene orchestrator.
- Removing the Docker-backed proof path for contributors who need or prefer it.
- Reclassifying full policy or CI requirements as optional.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`
  - `openspec instructions <artifact>`
  - `openspec validate --changes`

- Repo-local extensions retained:

  - `.githooks/pre-commit` as the tracked local orchestration layer
  - `.pre-commit-fast.yaml` as the default fast-lane runtime subset
  - `.pre-commit-config.yaml` as the canonical full proof surface

- Rejected parallel workflow:

  - Bypassing `pre-commit` entirely for local commits was rejected because it would trade
    latency for policy divergence.

______________________________________________________________________

## Decisions

- Decision: treat autofix-only failures as a narrower retry scope.

  - Rationale: when the first pass fails only because hook fixers modified files, rerunning
    the full staged set doubles the most expensive part of the hook path without adding new
    signal. The retry can safely narrow to the auto-fixed files while remaining conservative
    for any non-autofix failure block.

- Decision: default local commit traffic to `.pre-commit-fast.yaml`.

  - Rationale: the canonical full config remains the source of truth, but the tracked fast
    subset removes known orchestration overhead from the common commit path. Heavy
    enforcement toggles still route to the full config.

- Decision: prefer host execution for the default fast lane when the local pre-commit
  toolchain is available.

  - Rationale: the measured latency gap between Docker-backed and host-backed fast-lane
    runs is roughly an order of magnitude on this Windows environment. Preserving Docker as
    an explicit fallback retains portability without forcing every local commit through the
    slower path.

- Decision: stop always running `check-execution-boundary`.

  - Rationale: the hook already has a narrow file predicate. Unrelated commits should not
    pay a cross-cutting check that can be selected by file scope.

- Decision: route `.pre-commit-fast.yaml` through a scoped runner that still uses
  `pre-commit` hook environments.

  - Rationale: the expensive part of the Docker fast lane is the stock runner's repeated
    whole-repo diff probes, not the hook environments or file matching logic. A scoped
    runner can keep hook ordering, pinned hook revisions, and file selectors while using
    manifest-scoped file snapshots to detect hook-applied modifications.

- Decision: make the Docker fast lane honor the resolved fast config instead of forcing
  `.pre-commit-config.yaml`.

  - Rationale: Docker fallback should preserve the same tracked fast subset as the host
    default lane. Heavy enforcement already has an explicit toggle to route back to the full
    canonical config.

______________________________________________________________________

## Risks / Trade-offs

- Risk: the fast config can drift from the canonical full config.

  - Mitigation: keep the fast file small, limit it to the default commit lane, and validate
    the hook selection logic with unit tests.

- Risk: host fast-lane execution can diverge from the Docker path on a partially prepared
  workstation.

  - Mitigation: keep Docker as the explicit fallback path and preserve heavy enforcement on
    the canonical full config.

- Risk: narrowing autofix retries could hide unrelated failures if the parser is too loose.

  - Mitigation: only narrow when every failed hook block advertises
    `files were modified by this hook`; otherwise preserve the full original scope.

- Risk: even after host preference, Docker-backed runs still remain slower when contributors
  explicitly force that path.

  - Mitigation: document the trade-off as an operational choice rather than the default
    commit path.

- Risk: a scoped diff snapshot could miss hook-applied edits outside the resolved file set.

  - Mitigation: use the scoped runner only for `.pre-commit-fast.yaml`, where mutating hooks
    are file-scoped; keep the canonical full config on stock `pre-commit` semantics.

______________________________________________________________________

## Migration Plan

- Add the fast-lane config and switch `.githooks/pre-commit` to it by default.

- Prefer the host toolchain for that fast lane when `pre-commit` is locally available.

- Preserve heavy-enforcement routing to `.pre-commit-config.yaml`.

- Route fast-lane invocations through a scoped runner that reuses `pre-commit` hook
  environments while replacing repository-wide diff probes with file-scope snapshots.

- Make the Docker fallback pass the resolved fast config into that runner.

- Add unit coverage for fast-config selection and autofix-only retry narrowing.

- Re-measure representative commit-scoped pre-commit batches and retain the host-vs-Docker
  timing delta in the change evidence:

  - host stock fast config on 9 files: about 5.87s
  - host scoped runner on 9 files: about 4.03s
  - Docker stock fast config on 9 files: about 70.34s
  - Docker scoped runner on 9 files: about 23.76s
  - forced-Docker full hook on the 4-file implementation batch: about 43.81s

______________________________________________________________________

## Open Questions

- Should the repository later replace the mirrored fast config with a generated subset to
  reduce maintenance drift?
- Does the repository need host-toolchain readiness checks before automatically preferring
  host fast-lane execution on every workstation?
- Should the repo-local Python fast-lane checks eventually be fused into a single process to
  remove additional Docker bind-mount cold-start overhead?

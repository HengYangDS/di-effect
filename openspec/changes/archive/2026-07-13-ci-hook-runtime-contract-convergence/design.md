# Design: CI Hook Runtime Contract Convergence

---

## Context

The offline pre-commit cache gate already belongs to the CI pipeline and pre-commit runtime. Its
policy failure is a missing declared module edge, not a reason to copy cache logic into the
pipeline. The Node 26 policy proof is likewise a test-boundary defect, not a new JSON subsystem.

Git hooks execute before ordinary repository imports. The active or primary Pixi host env is the
canonical dependency-bearing interpreter; a version-compatible Homebrew interpreter is not an
equivalent runtime if it cannot import the hook's dependencies. The existing matrix runner already
uses `DI_EFFECT_ALLOW_EXTERNAL_PYTHON=1` to bound selected-interpreter child execution.

---

## Goals / Non-Goals

**Goals:**

- Keep one cache-preflight implementation in `repo.pre_commit` and declare its CI dependency.
- Keep one test JSON file loader in `tests._json`.
- Make the hook resolver choose only an import-ready canonical project interpreter by default.
- Preserve explicit external-interpreter support solely behind the existing bounded-child flag.

**Non-Goals:**

- Do not create a second hook bootstrap, CI cache implementation, JSON helper, or runtime manager.
- Do not change normal command-plane external-override policy outside `.githooks`.
- Do not install dependencies or mutate environments during hook selection.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - The official change, validation, and archive lifecycle.

- Repo-local extensions retained:

  - `proof-lane-execution` owns proof-hook runtime composition.
  - The tracked module-dependency, text-boundary, and hook interpreter contracts enforce the local
    implementation boundary.

- Rejected parallel workflow:

  - A new CI-cache or hook-runtime capability would duplicate the established pipeline and
    proof-lane owners. The only behavioral change is the hook admission rule.

---

## Decisions

- Add the CI-to-pre-commit module edge instead of duplicating `offline_cache_preflight`.
- Replace direct `json.loads(path.read_text())` with `tests._json.load_json_mapping_file`.
- Enumerate active and primary host-env interpreters before an external override. Consider an
  external override only when `DI_EFFECT_ALLOW_EXTERNAL_PYTHON=1` is explicit.
- Probe candidate interpreters for the Python floor and the `attrs` dependency required by the hook
  runtime before re-exec. Preserve the existing one-shot re-exec marker.
- Extend `proof-lane-execution` rather than `runtime-readiness`: this governs the executable hook
  proof path, not global runtime readiness or package support metadata.

---

## Risks / Trade-offs

- A canonical host env without `attrs` is no longer admitted merely because its Python version is
  high enough. This is intentional: it prevents the observed post-checkout import crash.
- A caller that relied on an unbounded global override must use the existing bounded-child flag;
  this preserves the matrix exception without making it a normal hook behavior.

---

## Migration Plan

- Add regression tests that fail under the version-only and override-first resolver.
- Make the minimal resolver and contract changes.
- Run focused tests, changed-scope policy, document artifact checks, and the governed Python matrix.
- Archive through the official OpenSpec lifecycle only after fresh evidence is green.

---

## Open Questions

- None. The existing matrix authorization flag supplies the bounded exception without a new policy.

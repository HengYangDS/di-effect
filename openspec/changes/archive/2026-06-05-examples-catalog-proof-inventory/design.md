# Design: examples-catalog-proof-inventory

---

## Context

`examples/` already has the right semantic roots: `core/`, `pipeline_dsl/`, and `data_platform/`.
The remaining defect is that docs, workflow controls, and tests each carried partial entrypoint
lists. That made the topology look current while executable proof could still miss stale example
code.

---

## Goals / Non-Goals

**Goals:**

- Make Python example workflow selection package-owned and testable.
- Keep `examples/index.md` as the human lookup projection.
- Separate public entrypoints, default sweep entries, runnable data-platform entries, spec-source
  entries, and opt-in e2e entries.

**Non-Goals:**

- No new example root directory.
- No compatibility import shell for removed APIs.
- No provider execution support claim.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `repo-ontology-governance`

- Repo-local extensions retained:

  - `di-effect repo workflow examples`
  - `di-effect repo workflow data-platform examples`

- Rejected parallel workflow:

  - Keeping separate hand-written entrypoint lists in docs, tests, and workflow controls. That
    preserves the drift that made stale examples pass unnoticed.

---

## Decisions

- Use a package-owned catalog module instead of generating docs from filesystem discovery. The
  examples tree contains private `_...` helpers and non-runner spec sources, so raw discovery would
  confuse authored public entrypoints with implementation support.
- Keep the quant daily e2e example opt-in. It requires optional dependencies and local integration
  services; it is not the default closeout proof for examples docs or fast workflow sweeps.

---

## Risks / Trade-offs

- The catalog is another maintained artifact. The index integration test reduces drift by requiring
  every cataloged public Python entrypoint to be listed in `examples/index.md`.
- The data-platform sweep is broader than before. The broader sweep is acceptable because each
  included path is a public runnable entrypoint and the command remains separate from the default
  generic examples sweep.

---

## Migration Plan

- Move workflow controls to catalog constants.
- Fix stale example imports/API usage exposed by the expanded proof.
- Keep future follow-up work in `examples/catalog-governance.md` until it becomes implementation.

---

## Open Questions

- Should `examples/data_platform/hot_path/pipeline.py` gain a narrative runner, or remain only a
  projection-backed spec source?

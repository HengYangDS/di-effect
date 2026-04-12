# Design: DocOS artifact and documentation gate alignment

---

## Context

The repository already has a reusable DocOS control plane:

- source metadata lives in tracked TOML under `docs/_meta/`,
- machine artifacts are generated outputs,
- quality gates enforce documentation invariants, and
- OpenSpec records behavioral changes to those gates.

Recent metadata upgrades introduced `stable_paths.toml` v2 fields and richer collection/ownership
control objects. The implementation drifted in four places:

1. `agent_manifest.json` generation did not fully honor schema-version semantics.
1. `generate_docos_artifacts.py` no longer matched the shared CLI wrapper contract in use at that time.
1. `check_doc_size.py` looked for path exemptions in a non-canonical directory.
1. `check_opaque_stage_markers.py` still referenced removed legacy planning paths.

---

## Decisions

1. Keep `docs/_meta/*.toml` as the single source of truth; generated JSON remains derived only.
1. Keep schema versioning authoritative: v2-only manifest fields are emitted only for v2 metadata.
1. Keep `generate_docos_artifacts.py` as a thin wrapper over shared CLI helpers and reusable
   generator modules; do not fork a DocOS-specific CLI stack.
1. Keep docs-root path exemptions canonical and remove stale legacy targets instead of expanding
   allowlists for dead paths.
1. Lock the fixes with focused unit tests instead of relying on ad hoc manual reruns.

---

## Verification

- `python -m pytest tests/unit/scripts/test_check_doc_size.py tests/unit/scripts/test_check_opaque_stage_markers.py tests/unit/di_effect_tooling/test_docs_manifest.py tests/unit/scripts/test_generate_docos_artifacts.py --cov-fail-under=0`
- `python -m pytest tests/unit/di_effect_tooling/test_docs_manifest_completeness.py --cov-fail-under=0`
- `python -m scripts.docs.generate_docos_artifacts`

# Proposal: Align DocOS artifacts and documentation gates

---

## Intent

Close contract drift between DocOS control-plane metadata, generated machine artifacts, and the
documentation quality gates that validate those artifacts.

---

## Scope

In scope:

- propagate `stable_paths.toml` v2 metadata into `agent_manifest.json` with version-aware behavior;
- keep `generate_docos_artifacts` executable through the shared CLI config contract;
- load `.size_exemptions.txt` from the docs root directory;
- remove stale legacy path aliases from the opaque stage marker gate; and
- regenerate tracked DocOS machine artifacts from source metadata with focused regression tests.

Out of scope:

- redesigning the DocOS model or introducing a parallel documentation workflow;
- changing runtime/provider behavior outside documentation and quality governance; and
- reclassifying repository capabilities beyond the existing `quality` surface.

---

## Approach

Reuse the existing `di_effect_tooling.docs` generators, shared CLI config helpers, and current
quality-gate scripts. Fix the thin orchestration layer and policy inputs rather than layering new
repo-local abstractions on top.

---

## Affected Specs

- [OpenSpec quality-oriented spec group](../../../specs/README.md#quality-oriented)

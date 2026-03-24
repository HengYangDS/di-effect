# Tasks: Harden OpenSpec Capability Taxonomy

---

## Status

- State: archived
- Progress: 10/10 completed
- Last Updated: 2026-03-24

---

## Completed Work

---

## 1. Official Surface Alignment

- [x] 1.1 Update OpenSpec config, templates, and reference docs from `domain` wording to `capability` wording.
- [x] 1.2 Define the local `.codex/` regeneration contract and add a tracked root `skills/di-effect-openspec-workflow` bridge.
- [x] 1.3 Clarify archive authority and historical capability semantics in the OpenSpec README surfaces.

---

## 2. Validator Hardening

- [x] 2.1 Extend `check_spec_deltas.py` for capability wording, optional boundary design docs, and `RENAMED Requirements` support.
- [x] 2.2 Extend `check_openspec_change_completeness.py` to validate proposal capability contracts and new-capability design requirements.
- [x] 2.3 Update focused unit tests for the new capability semantics and failure modes.

---

## 3. Capability Boundary Governance

- [x] 3.1 Add `design.md` boundary maps for the live `governance`, `quality`, `agentic`, and `architecture` capabilities.
- [x] 3.2 Update governance, quality, and agentic deltas to codify taxonomy governance, official surface reuse, and validator alignment.

---

## 4. Verification

- [x] 4.1 Run focused pytest coverage for the OpenSpec checks.
- [x] 4.2 Run Ruff plus official and repo-local OpenSpec validation commands.

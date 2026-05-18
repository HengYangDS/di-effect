# Design: absorb-design-prep-docos-rebalance-policy

---

## Context

Current `di-effect docs rebalance` finds merge, split, and file-depth issues. The retained
design-prep config adds a second dimension: directory shape. That material is useful only if the
runtime implements the policy keys; copying the TOML without code would create dead configuration.

---

## Goals / Non-Goals

**Goals:**

- Make DocOS rebalance directory-shape policy executable.
- Keep generated DocOS output out of authored-doc structure profiles.
- Close the retained rebalance config entry as absorbed with tests.

**Non-Goals:**

- Rewriting the whole rebalance report model.
- Introducing generated report truth.
- Resolving other remaining config-policy paths.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Active change folder under `openspec/changes/`.
  - Capability delta for `document-lifecycle`.
  - Official archive workflow for closeout.

- Repo-local extensions retained:

  - `.config/tooling/docs/rebalance.toml` as the DocOS rebalance policy source.
  - `.config/tooling/repo/design_prep_resolutions.toml` as the design-prep resolution ledger.

---

## Decisions

- Filter excluded docs before profile construction so `_generated/**` never affects directory
  counts.
- Add directory findings after file findings and sort output by path/kind for stable reports.
- Treat directories with numeric shard naming as intentionally sharded for flat-file findings.

---

## Risks / Trade-offs

- Risk: stricter directory-shape reporting increases findings. Mitigation: `fail_on_findings`
  remains policy-controlled and false as of 2026-05-18.
- Risk: generated-doc exclusion hides projection shape. Mitigation: generated projection shape is
  not authored-doc structure and should be governed by generator checks instead.

---

## Migration Plan

- Add runtime options and findings.
- Update tracked policy defaults.
- Add focused unit tests.
- Validate OpenSpec, tests, and design-prep reports.

---

## Open Questions

- None.

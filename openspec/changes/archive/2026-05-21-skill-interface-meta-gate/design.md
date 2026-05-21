# Design: Gate Skill Interface Metadata

---

## Context

The tracked skill interface has two local files: the interface body carries host-neutral UI
metadata, and the sidecar carries DocOS machine-document metadata. Existing scanner checks validate
interface prompts and foreign skill tokens, but not the sidecar.

---

## Goals / Non-Goals

**Goals:**

- Keep interface metadata sidecars in the same structural skill scan as the interface file.
- Reuse the existing sidecar path and schema reference as the SSOT.
- Avoid duplicating the full DocOS machine-doc registry validator.

**Non-Goals:**

- Add a new schema.
- Validate sidecar owner, description, or freshness fields.
- Replace docs governance checks.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - The existing `agent-surface-contracts` capability owns tracked skill interface invariants.

- Repo-local extensions retained:

  - `skill-scan` remains the local structural scanner for skill portfolio drift.
  - DocOS registry checks remain the broader machine-document schema authority.

- Rejected parallel workflow:

  - A dedicated sidecar scanner was rejected because the invariant is inseparable from interface
    structural drift.

---

## Decisions

- Check sidecar presence only when the interface file exists.
- Parse the sidecar with `tomllib` and treat invalid TOML as schema-ref drift for the scanner's
  narrow purpose.
- Emit `missing_interface_meta` for absent sidecars and `interface_meta_schema_mismatch` when
  `schema_ref` differs from `resources/schema/docos/skill-interface.schema.json`.
- Do not inspect optional sidecar fields; existing docs governance remains responsible for full
  machine-doc sidecar policy.

---

## Risks / Trade-offs

- Invalid TOML is reported as schema mismatch rather than a separate parse issue. Mitigation: docs
  governance catches syntax and registry detail; `skill-scan` only needs a deterministic structural
  row.
- The sidecar schema path is a string constant. Mitigation: this is the current tracked schema
  authority and all existing skill sidecars already use it.

---

## Migration Plan

- Add the sidecar presence and schema-ref checks to `skill_scan.py`.
- Add focused unit tests for missing and mismatched sidecars.
- Update skill-evolution guidance and OpenSpec.
- Run focused and closeout gates before archiving the change.

---

## Open Questions

- None.

# Design: harness-map-row-content-contract

---

## Context

The agent harness map is the machine-readable compression of a broad analysis surface. It already
guards the required surface ids, authority boundaries, external-reference posture, residue proof
refs, and stale dossier phrasing.

The remaining weakness is row content. A map can retain the right ids while losing the content that
makes a row auditable: constraint text, coverage refs, evidence patterns, finding status, or
question text. That is especially risky for the long-context agent-harness discussion because the
central claim is coverage over many surfaces, not one implementation file.

---

## Goals / Non-Goals

**Goals:**

- Fail closed when harness evidence rows lose required content.
- Keep validation local and deterministic.
- Reuse the existing read-only harness doctor and existing `agent-surface-contracts` capability.
- Keep external references dated evidence rather than live remote authority.

**Non-Goals:**

- No new harness runtime, generated map source, remote crawler, or authority layer.
- No change to required surface-family ids, external reference ids, or residue ids.
- No cleanup of unrelated retained task worktrees.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`, delta specs, validation, and archive lifecycle.
  - The existing `agent-surface-contracts` live capability.

- Repo-local extensions retained:

  - `di-effect repo check governance agent-harness` as the read-only local doctor.
  - Repo-local machine map schema in `docs/_meta/agent_harness_surface_map.json`.

- Rejected parallel workflow:

  - A separate harness schema generator is rejected because the immediate defect is validator depth,
    not source-of-truth generation.

---

## Decisions

- Extend the current doctor rather than add a second check: row-level evidence belongs to the same
  map contract and should fail in the same governance command.
- Use local path and top-level field references for `conversation_constraints.covered_by`: this
  keeps coverage references auditable without interpreting arbitrary prose anchors as authority.
- Compare external evidence dates against the map `last_updated` date after ISO parsing: a map
  cannot honestly contain evidence observed after the map claims it was last updated.
- Keep remote freshness out of the check: external URLs remain dated evidence rows, and recrawling
  is a research activity, not a local policy gate.

---

## Risks / Trade-offs

- Stricter validation can break sparse fixtures. Mitigation: update fixtures to model valid maps
  when they claim valid-map behavior.
- `covered_by` validation stays shallow for dotted map-field refs. Mitigation: require the top-level
  field to exist and reserve deeper semantic validation for a future schema-generation transition.
- Date validation still depends on manually recorded observations. Mitigation: require ISO parsing
  and map-date ordering while avoiding remote fetches.

---

## Migration Plan

- Add the OpenSpec delta and focused tests.
- Extend the doctor helper functions for date parsing and row-content validation.
- Update harness test fixtures to carry the row content required by the stricter contract.
- Validate with focused tests, harness governance checks, OpenSpec checks, docs checks, and
  fast-cached policy.

---

## Open Questions

- Should a separate transition generate the harness map from smaller SSOT fragments after the schema
  stabilizes?

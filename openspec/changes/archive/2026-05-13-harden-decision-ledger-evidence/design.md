# Design: Harden Decision Ledger Evidence

---

## Context

ADR/DEC versioning now separates semantic decision authority from editorial freshness. That only
works if each ledger row contains audit-ready evidence. Generic cells such as `Decision body` and
`unit test` are ambiguous: they look like evidence but do not name the section, spec, proof,
registry, or review artifact that supports the row.

---

## Goals / Non-Goals

**Goals:**

- Make historical ADR/DEC metadata checks reject known generic evidence tokens.
- Reuse one evidence-quality predicate for both existing-record scans and new decision update
  authoring.
- Replace existing generic ledger evidence with concrete section or machine-truth references.
- Keep the rule conservative enough to avoid pretending that tooling can judge all prose quality.

**Non-Goals:**

- Do not force every evidence cell to be a Markdown link in this change.
- Do not infer rationale changes or increment semantic versions for evidence-cell repair.
- Do not introduce a second changelog outside `Decision Change Ledger`.

---

## Decisions

- Add a shared ledger-quality module under the decision authoring namespace. The update runtime and
  quality gate both import it, so generic-token policy cannot drift between write-time and scan-time
  enforcement.
- Treat `Decision body`, placeholder tokens, empty marker tokens, and generic proof names as invalid
  evidence. A concrete body anchor, OpenSpec path, proof path, registry path, or named review
  artifact remains valid.
- Migrate legacy rows without adding new semantic ledger rows. The authority did not change; only
  the evidence pointer became more faithful.
- Keep update CLI behavior unchanged except for consuming the shared predicate.

---

## Risks / Trade-offs

- The classifier cannot prove that a link's target fully supports the authority delta. It blocks the
  known non-evidence class and leaves semantic review to humans and follow-up audit waves.
- Some historical rows can only point to broad body sections because the original changes predate
  current evidence discipline. This is still more faithful than a generic `Decision body` token and
  keeps the historical record auditable.

---

## Migration Plan

- Add shared classifier and wire it into existing-record metadata validation.
- Update unit fixtures and add a failing generic-evidence case.
- Replace legacy `Decision body` cells in primary ADR/DEC ledgers.
- Update templates, README guidance, operating model, and OpenSpec lifecycle requirements.
- Validate, archive, commit, and locally close out the task branch.

---

## Open Questions

- None.

# Design: agent-harness-doctor

---

## Context

The agent harness surface map deliberately stays descriptive. It records the surface families and
boundaries needed for broad harness analysis, but the repository still needs an executable guardrail
that prevents silent map drift.

This change adds that guardrail as a governance check, not as a new harness authority.

---

## Goals / Non-Goals

**Goals:**

- Validate the harness map's structure and required ids.
- Validate that non-runtime canonical paths exist or glob-match.
- Validate that external reference models stay framed as evidence, reference, or non-authoritative
  comparison.
- Validate that conversation constraints and first-principles completeness tests remain present.
- Expose the check through the existing command-plane registry.

**Non-Goals:**

- Generate the harness map.
- Validate every semantic sentence in the research dossier.
- Require clean-checkout runtime state under `var/**`.
- Add Chronicle-bound completion claims.

---

## Decisions

- Use `repo check governance agent-harness` instead of `control-plane doctor`. The check validates
  tracked repository surfaces and map shape, so the repo governance command family is the right
  owner.
- Use a `RootIssueCheck` callable. The check has no command-specific options and matches existing
  governance check declarations.
- Split CLI from inspection logic. The surface collector owns repository inspection; the CLI module
  owns only command declaration and reporting.
- Treat `var/**` canonical paths as runtime references. Their absence in a clean checkout is not a
  failure because runtime state is generated evidence, not tracked owner truth.

---

## Validation Strategy

- Unit-test the collector with a valid fixture map.
- Unit-test missing required surface family detection.
- Unit-test missing non-runtime canonical path detection.
- Unit-test absent `var/**` runtime reference tolerance.
- Unit-test unbounded external reference detection.
- Unit-test CLI declaration shape.
- Run the new public command on the real repository map.
- Run command-plane registry, OpenSpec, docs, skill activation, and focused pytest gates.

---

## Risks / Trade-offs

- Risk: The doctor becomes a second ontology. Mitigation: it validates the existing map and
  Tao-layer boundaries only; it does not invent new layers.
- Risk: The check is too strict for runtime state. Mitigation: `var/**` is explicitly optional.
- Risk: The check misses deeper semantic drift. Mitigation: this slice closes structural drift; a
  deeper semantic doctor can be a separate governed transition after repeated evidence appears.

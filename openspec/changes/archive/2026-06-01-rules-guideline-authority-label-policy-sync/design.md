# Design: Rules Guideline Link Authority Convergence

---

## Decision

Keep the existing authority chain:

```text
agent_guide_contract.toml -> doc_native_markdown.toml -> shared reference-label runtime -> guide/docs gates
```

The guide checker now validates that semantic labels declared by the guide contract are present in
the native Markdown canonical-target policy. The validation covers labels from these guide-contract
tables:

- rules-root authority rows
- rules-root placement rows
- agent-guide authority rows
- agent-guide required-reading rows
- agent rule role rows
- guideline role rows
- AI Assistant projection role rows

If the guide contract says a target surface is `Guideline Split Documents`, `Repo policy`, or
`AI Assistant Rules`, the native Markdown policy must configure that same target/label pair before
the active guidance can pass.

## Boundary

This change does not make every Markdown link globally canonical. Local section links, ADR evidence
anchors, runbook IDs, and code-path examples can still use contextual labels where they are not an
authority/projection surface. The strengthened boundary is narrower: guide-contract authority and
projection labels become machine-checked inputs to the existing reference-label gate.

## Consequences

- A new rules/guidelines/AI Assistant role row cannot silently introduce path-shaped link labels.
- `.aiassistant/rules` remains a host projection because the role labels must point back to
  canonical repository surfaces and pass the same active guide check.
- The policy has some duplicated target/label facts by design, but the duplication is now checked:
  guide-contract labels are the role declarations, and native Markdown policy is the link-label
  enforcement table.

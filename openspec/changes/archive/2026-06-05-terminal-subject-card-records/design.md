# Design: Terminal Subject Card Records

---

## Boundary

The owner surface is the shared subject-card contract in
`di_effect_contracts.repo.subjects.cards`. The terminal architecture helper owns the selected
BP-034 row set. This keeps reusable schema authority separate from the terminal default records.

The row set is target navigation data:

1. It names owner surfaces and allowed roots.
1. It binds subjects to contract refs, IR-family refs, artifact refs, proof refs, evidence refs, and
   Chronicle refs.
1. It records forbidden context classes that agents must not treat as authority.
1. It does not infer subjects from the filesystem, run proofs, generate semantic graphs, or activate
   provider backends.

## Shape

Each card is intentionally small:

```text
subject_id
subject_kind
rail
owner_package
owner_surface
contract_refs
allowed_root_refs
ir_family_refs
artifact_refs
proof_closure_refs
proof_command_refs
evidence_refs
chronicle_refs
forbidden_context_refs
token_budget_note
support_claim
```

The required terminal kinds mirror BP-034 Phase 1:

```text
package, docs, dataset, feature, model, backtest, service, hot_projection
```

## Alternatives

- Put subject cards directly in `TerminalArchitectureContract`.
  Rejected because the row shape is useful for capsules, semantic graph projections, and proof
  lanes beyond BP-034.
- Generate cards by scanning the repository.
  Rejected because the first landing needs explicit owner and proof facts, not another heuristic
  discovery layer.
- Treat existing governance subjects as the subject-card schema.
  Rejected because `GovernanceSubject` is transition-planning input and lacks allowed roots,
  proof-command refs, evidence refs, and token-budget constraints.

## Proof

Focused proof covers:

1. shared row normalization and validation;
1. required terminal subject ids and kinds;
1. terminal architecture payload projection; and
1. negative validation for missing terminal subject-card coverage.

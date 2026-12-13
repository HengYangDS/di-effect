# Design: Bind IR Governance To The Contract The Platform Declares

## Context

The capability's code exists in two places. `target_architecture.py` declares the selected quant
platform target as structured data: the seven execution artifact kinds, the query boundary
(`substrait.logical` for the logical artifact, `dolphindb.execution` for the warehouse), four role
membranes, and a validator that returns issue strings. `ir/storage/canonical.py` and `cas.py` sort
mapping keys at every level, encode deterministically, hash with SHA-256, and write one path per
digest.

The tests that exist reach part of it: the target's planes and constants, membrane deletion tests
and forbidden ownership, peer-warehouse rejection, incomplete-membrane reporting; and, for IR, the
determinism of building one payload, the idempotence of writing it twice, the envelope binding, and
the `sql.steps` logical query. What no test reaches is every failure path the capability's scenarios
name, and the key-order rule.

## Goals / Non-Goals

- Goal: every remaining scenario of `ir-governance` is bound by a test that fails when its clause is
  broken.
- Goal: the capability states only what the repository proves; a clause the repository cannot
  falsify is rewritten to its mechanism or removed to the capability that owns the mechanism.
- Non-goal: producing runtime-ready execution artifacts.
- Non-goal: judging whether an integration is a shadow framework.

## Decisions

### D1 — Remove "No Wrapper Empire Around Selected Frameworks"

The requirement and its scenario are both judgments: integrations stay thin and do not recreate a
upstream tool's generic platform mechanism; repo code stays limited to contracts, IR, lowering,
membranes, projections, evidence, continuity drills, and proof harnesses. No test decides whether a
module is a "shadow framework". The nearest enforceable mechanism the repository has is a different
rule — a repo-owned function may not be a second passthrough that only forwards its parameters to
another module — and `layer-direction` owns it, bound by `test_a_forwarding_wrapper_is_reported`.

Keeping this requirement would leave a claim no test can falsify in the accepted spec, and rewriting
it to the passthrough rule would state `layer-direction`'s rule a second time. Neither the removed
requirement nor its scenario names the passthrough rule, so its removal leaves no enforceable rule
unowned.

### D2 — Rewrite "Explicit Execution IR Stack" to the contract property

The requirement's first sentence, "The IR governance model MUST define explicit execution artifacts",
is what the repository does: `EXECUTION_ARTIFACTS` names the seven kinds and
`_execution_artifact_issues` reports a contract that lacks one. The scenario's last clause, that
artifacts "MUST remain downstream from semantic IR rather than replacing it", assumes runtime-ready
artifacts exist; `EXECUTION_ARTIFACTS` has no production consumer outside `target_architecture.py`,
and no code in the repository emits an execution artifact.

The scenario therefore reads on the contract: the seven kinds are distinguished in order, a contract
missing one is reported, and the kinds are carried beside the logical query boundary in one
projection — `to_dict` holds `execution_artifacts` and `query_boundary` together. The digest
addressing of stored artifacts is bound where it belongs, in the digests requirement
(`test_emit_pipeline_ir_binds_one_digest`). The design records what is not asserted: whether a target
generates runtime-ready artifacts downstream is that target's property, and no test here would see it.

### D3 — Bind the query boundary's two failure paths

`_query_boundary_issues` reports two things: a logical artifact other than `substrait.logical`, and
a warehouse execution artifact other than the DolphinDB-native one. Neither is exercised. Two tests
construct a target with each one wrong and assert the exact issue string. The requirement's sentence
that no Substrait plan is built — the stored logical query is `sql.steps` — is bound by the existing
`test_build_query_logical_ir_from_sql_step`; it goes on the same acceptance line, since it proves a
clause of the same requirement and no scenario of its own.

### D4 — Bind the key-order digest rule with a byte-equality test

IR serialization sorts mapping keys at every level: `cas_hash` and `write_cas_json` call the JSON
helpers with `sort_keys=True`, and `canonicalize_value` normalizes nested mappings before payloads
are built. `write_cas_json` stores that text under the SHA-256 of the same text. The new test builds
two payloads whose nested mappings differ only in insertion order, writes each to its own CAS root,
and asserts that both stored texts are identical byte for byte, that both digests are equal, that the
digest matches `cas_hash`, and that the stored text parses back to the same payload. Byte equality is
the observable; a text that kept insertion order could not be equal. The test also asserts the nested
keys appear in sorted order in the stored text and that the digest is the SHA-256 of that text, so a
serializer that dropped `sort_keys`, or a hash that used another algorithm, fails.

The first mutation attempt targeted `canonicalize_value`'s own sort and moved no test: the digest
path sorts at the serializer, and the canonicalizer is not on it. The recorded mutations name
`sort_keys` in `cas_hash` and `write_cas_json` for that reason.

The idempotence scenario stays bound to `test_write_cas_json_is_deterministic`, and its path-naming
clause is bound by `test_emit_pipeline_ir_binds_one_digest`, which asserts the stored path's stem is
the digest.

### D5 — Hold every membrane field, not two

The first membrane scenario requires the record to state inputs, outputs, obligations, fallback,
alternates, forbidden ownership, and deletion test. The existing test checks two of those fields and
a superset of the framework set. A new test beside it asserts the exact framework set and that every
membrane states every field, so removing a membrane, or losing its fallback or its cold-exit
substrate, fails. The second scenario stays bound to the existing incomplete-membrane reporting test.

### D6 — The delta carries the acceptance lines

`test_spec_acceptance` reads the main spec, and `openspec archive` replaces a requirement's text with
the delta's. Acceptance lines therefore live in the delta, as the 12-11 Change did, or the archive
would drop them. Requirements whose text does not change are still `MODIFIED` in the delta: that is
the only block that carries a scenario's acceptance line through the archive.

## Risks / Trade-offs

- The rewritten execution-IR scenario is narrower than the original sentence. A future emitter that
  produced execution artifacts without binding them to the semantic IR would not be caught here;
  the contract test would keep passing. The trade-off is honest: the repository cannot prove a
  property of artifacts it does not produce.
- Removing the wrapper requirement narrows `ir-governance` to the three artifacts concerns and the
  membrane record. A reader looking for the framework-thinness rule finds it in `layer-direction`;
  the delta's migration note names it.
- The capability's `## Purpose` still describes only IR digests while three of its four remaining
  requirements concern the target architecture contract. That predates this Change, and no delta can
  carry a purpose; it is recorded as a follow-up for the next Change that touches this capability.

## Migration Plan

No runtime rule changes. The removed requirement's mechanism remains enforced by `layer-direction`'s
spec and its acceptance test, and the next change that adds an integration of a selected framework is
reviewed for the shadow-framework judgment, which no test asserts.

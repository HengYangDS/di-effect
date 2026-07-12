# Design: Governance Advice Engine

---

## Context

`GovernanceRuntimeAdapters` already exposes `advice_producer`, and adapter results already merge
advice refs into evidence refs, backend refs, run metadata, outcome metadata, and external payloads.
The missing implementation is a concrete local producer that the external filesystem runtime can
inject.

The correct current-LTS shape is intentionally small: a deterministic local JSON artifact. It makes
the advice role observable and useful without pretending to be an AI agent, a provider executor, or
a mutation gate.

---

## Decisions

1. Add `FilesystemAdviceProducer` alongside `FilesystemStateScanner` in the concrete filesystem
   observe module instead of adding another flat adapter module or widening the runtime adapter
   module.
1. Use `produce_advice(plan, evidence_bundle)` as the canonical method so the existing runtime
   invocation path needs no protocol change.
1. Write one JSON artifact per plan id under `sink_ref`, defaulting to `var/evidence/advice`.
1. Include only bounded refs and scalar facts: plan id, mode, profile id, pack id, transition id,
   evidence bundle id, subjects, owner surfaces, source refs, proof ids, replay commands, evidence
   refs, unsupported actions, and deterministic recommendations.
1. Cap evidence refs and replay commands in the advice payload to keep agent context and CLI
   artifacts bounded.
1. Make the external CLI inject the advice producer only behind `--filesystem-runtime`, matching the
   existing scanner/proof/evidence/Chronicle/projection policy.
1. Extend compact summary output with an `advice` flag because humans and agents should not parse
   JSON just to know whether an advice artifact was produced.

---

## Boundaries

- Advice is an evidence artifact, not provider persistence.
- Advice does not execute providers, mutate files, roll back changes, block execution, or enter auto
  mode.
- The producer is deterministic and local; AI/model-backed advice remains a future adapter behind
  the same bounded-ref membrane.
- No compatibility wrapper, alias module, or forwarding shell is introduced.

---

## Proof Plan

- Unit test the direct filesystem advice producer payload.
- Update full filesystem runtime tests to require advice refs and backend refs.
- Update external CLI JSON and summary tests to require advice output.
- Run focused governance tests, quality checks, runtime-floor compatibility checks, OpenSpec
  validation, and diff hygiene before closeout.

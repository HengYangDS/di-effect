# Design: promotion-readiness-proof-cache

## Context

`di-effect repo autonomy execution-capsule` is intentionally read-only and calls promotion
readiness with `run_checks=False`. That preserves bounded continuation behavior, but it also means
the capsule cannot distinguish "no proof has run" from "a strict preflight proof passed moments ago".

## Approach

Promotion readiness remains fail-closed by default. A new explicit `--record-proof` flag writes one
bounded JSON artifact after `--run-checks` builds the payload. The artifact records schema version,
stage, roots, workspace head/dirty state, verdict, blocker ids, required actions, evidence refs, and
compact gate rows. It does not store full command transcripts.

The global execution capsule reads that latest artifact through promotion-readiness helpers and
validates it against the live fail-closed payload. A proof is fresh only when schema, stage,
promotion root, primary root, HEAD, and dirty state match. Missing, invalid, or mismatched proof is
reported as `missing`, `invalid`, or `stale`; it never flips the live readiness payload to ready.

## Risks

- A proof cache can become stale immediately after another edit. The freshness check compares the
  current promotion workspace state before exposing the proof as usable evidence.
- The cache is local runtime evidence, not tracked source truth. The capsule reports the artifact
  ref and freshness status rather than embedding proof details in continuation text.

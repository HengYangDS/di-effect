# Design: Semantic Owner Key Review

---

## Context

The semantic identifier review gate intentionally treats structured keys ending in `_owner` as
review-required because those names often smuggle vague ownership concepts into machine contracts.
The agent harness surface map had an `authority.normative_owner` key, but the value is an OpenSpec
path: it is a normative authority reference, not an owner.

## Decision

Rename the key to `normative_authority_ref` in the machine JSON map, checker requirements, and
focused tests.

## Alternatives Considered

- Add `normative_owner` to `.config/tooling/repo/semantic_identifier_review.toml`.

  Rejected because it preserves the misleading owner suffix and grows the exception set.
- Keep the JSON key and suppress the full policy finding.

  Rejected because pre-push is correctly catching schema vocabulary drift before remote publication.

## Validation Boundary

The checker still validates the referenced OpenSpec document and required heading text. The change
only corrects the structured key name so the JSON authority map matches its semantics.

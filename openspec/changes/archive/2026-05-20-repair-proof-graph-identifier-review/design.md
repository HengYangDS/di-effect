# Design: Repair proof graph identifier review

---

## Context

The proof graph packet already keeps backend-native metadata subordinate to repo-owned evidence. The
failing key was not the semantics; it was the identifier shape. `canonical_owner` invites a generic
ownership interpretation, while the packet needs to reference the repo-owned rule artifact
authority.

## Decision

Use `canonical_authority_ref` for the RuleArtifact field. This keeps the key reviewed, precise, and
aligned with the repository's authority vocabulary.

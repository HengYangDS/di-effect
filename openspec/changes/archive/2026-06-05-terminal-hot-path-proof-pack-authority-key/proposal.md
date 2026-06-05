# Proposal: terminal-hot-path-proof-pack-authority-key

---

## Why

The terminal hot-path proof pack introduced an unsupported-runtime claim key ending in `_owner`.
Semantic identifier review treats owner-suffixed structured keys as reviewed governance vocabulary,
and the new key was not a durable ownership field.

---

## What Changes

In scope:

- Rename the unsupported-runtime claim key to use `_authority`.
- Align active data-platform wording with the authority term.
- Keep semantic identifier review green without adding a new retain exception.

Out of scope:

- Changing native hot-path proof-pack validation behavior.
- Changing carrier role decisions or unsupported-runtime claim values.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: subject=terminal-hot-path-proof-pack; reuse=extend; change=unsupported runtime
  claim naming uses authority wording instead of owner-suffix governance vocabulary;
  facet:surface=schema; facet:lifecycle=validation

---

## Impact

- Affected code:

  - terminal hot-path proof-pack projection
  - terminal contract proof-pack tests
  - data-platform OpenSpec wording

- Validation:

  - focused terminal contract tests
  - semantic identifier review

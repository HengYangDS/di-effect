# Design: terminal-hot-path-proof-pack-authority-key

---

## Decision

Use `arrow_or_safetensors_as_mutable_ndarray_authority` for the unsupported-runtime claim key. The
claim describes a rejected semantic authority, not ownership of an artifact or team-owned surface.

---

## Rejected Alternatives

- Add the `_owner` key to semantic identifier retain policy.

  Rejected because the key is not a durable owner field and does not need an exception.

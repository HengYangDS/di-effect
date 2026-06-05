# Design: work-tracking-env-fallback-metadata-removal

---

## Decision

Work-tracking env helpers return one value: the resolved mapping they are responsible for. The
merged-env helper returns the process-plus-overlay env map, and the overlay helper returns only the
selected env-file payload.

The retired fallback metadata payload is removed instead of being returned as an empty or
always-false compatibility shape.

---

## Rejected Alternatives

- Keep returning `{}` as the second tuple element.

  Rejected because the tuple shape would still encode the retired metadata contract as active API
  behavior.
- Keep returning `token_fallback_applied=False` and `url_fallback_applied=False`.

  Rejected because these fields describe behavior that no longer exists and force every caller to
  preserve historical unpacking.

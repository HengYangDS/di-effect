# Design: Proof Double Strict Typing

---

## Context

The repository treats tests that prove governance behavior as proof assets. Those assets are
executed by ordinary test lanes and also scanned by full strict quality profiles before remote
publication.

The failing pre-push evidence was narrow: a fake fingerprint provider and a fake issue-check runner
used untyped varargs/kwargs in a focused Markdown reference-label cache test.

---

## Decision

Keep the production implementation unchanged and repair the proof asset:

- Annotate fake varargs/kwargs as `object`.
- Recover callables from keyword payloads with `typing.cast`.
- Preserve the test's existing behavioral assertion that the policy file participates in the cache
  fingerprint.

This keeps the strict profile as the authority and avoids adding any exception budget.

---

## Alternatives

- Add a strict-audit exception for tests: rejected because it weakens the proof lane.
- Loosen the fake signatures: rejected because it repeats the failing shape.
- Add a new helper abstraction for this single test: rejected as unnecessary entity growth.

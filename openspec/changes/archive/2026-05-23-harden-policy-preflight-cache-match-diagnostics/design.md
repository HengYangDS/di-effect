# Design: Policy Preflight Cache Match Diagnostics

---

## Boundary

The diagnostic belongs in the shared preflight cache mechanics because that layer owns cache path
resolution, entry loading, key lookup, fingerprint comparison, and output comparison. Concrete
policy checks should not duplicate those mechanics.

Entrypoint payload diagnostics remain in the entrypoint adapter because only that layer knows when a
policy step command does not map to the declared Python module or carries an unsupported payload.

## Diagnostic Shape

`Preflight cache payload diagnostic` reports:

- cache key
- bound module
- reason
- bounded payload tokens
- bounded command tokens

`Preflight cache match diagnostic` reports:

- cache key
- resolved cache path, repo-relative when possible
- entry count
- key presence
- cached fingerprint
- expected fingerprint
- output comparison status
- hit status and reason

## Invariants

- Diagnostics use existing `DI_EFFECT_POLICY_CACHE_DIAGNOSTICS` gating.
- Diagnostics use the repository output surface, not raw `print`.
- Cache matching semantics stay unchanged; the match result is only made inspectable.

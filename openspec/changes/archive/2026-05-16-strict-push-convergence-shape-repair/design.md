# Design: strict-push-convergence-shape-repair

---

## Approach

Remove the private helper that delegates directly to `select_transition_pack` and call the canonical
selector at the only call site. The existing import already provides the canonical callable.

## Alternatives

- Keeping the helper with an allowlist was rejected because the helper does not add behavior or
  clarify ownership.

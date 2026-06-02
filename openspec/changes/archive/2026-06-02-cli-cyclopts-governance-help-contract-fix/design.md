# Design: CLI Cyclopts Governance Help Contract Fix

---

## Decision

Keep the migrated command implementation unchanged and fix the proof contract. The public help
delegation test should assert a token that Cyclopts intentionally renders for the command:

- `Block historical second-authority residue`

The old token, `Work-Tracking Convergence Residue`, is the internal `RootIssueCheck` title. After
the command became a Cyclopts app, that title remains part of check reporting, but it is no longer
the stable top-line help text.

## Boundary

This fix does not change the command behavior, command registry, help lock, or pilot command set. It
only aligns the test with the public Cyclopts help surface that remote portability CI already
exercises.

## Proof

Closure requires:

- the failed hosted test target,
- focused command-plane help delegation tests,
- OpenSpec validation and post-archive checks,
- changed-scope policy gates,
- remote `dev` and `master` CI success.

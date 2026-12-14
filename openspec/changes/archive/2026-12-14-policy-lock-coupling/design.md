# Design

## Context

See `proposal.md` — Why. What shapes the approach:

- The policy holds two tables, `exception` and `unpatched`, and every row names a `package`.
  `noxfile.judge_exceptions`, `judge_unpatched` and `judge_policy` read those names against the
  findings pip-audit reports; `noxfile._distribution` is the one normaliser, and every name that
  reaches a judge has passed through it.
- `uv.lock` is TOML with one `[[package]]` table per locked distribution, each carrying a `name`.
- The repository's tests read repository files through `tests._factories.repository_root()`; this
  test reads two of them.

## Goals / Non-Goals

**Goals:**

- A record whose package the lock does not carry fails in `tests-3.14`, without a network call and
  without the check group installed.

**Non-Goals:**

- Replacing the `audit` session, which alone reads advisories.
- Checking a locked version or a fix release.
- Changing a judge, a record or the policy's shape.

## Decisions

### D1 — Read `uv.lock`, do not resolve

`uv.lock` is this repository's own statement of what is locked, it sits in the checkout, and
`tomllib` reads it. A resolver call would need the network, the uv binary and a synced environment to
answer a question the lock already answers, and it would make the test's result depend on the
resolution of the day.

### D2 — One normaliser, in its existing owner

The test compares through `noxfile._distribution` instead of repeating the expression, so a row
written `Apache_DolphinScheduler` matches `apache-dolphinscheduler` in the lock, and a later change
to the rule reaches both. The test module already imports `noxfile` and calls its judges; reaching one
private helper keeps the rule in one place, which is worth more than the underscore.

### D3 — The test binds presence, not exposure

It states that a record names a package the lock carries. It does not state that the advisory exists,
that the locked version is affected, or that no release fixes it; `audit` decides those, and a record
can pass this test and still be one the judges remove on the next run.

Only a package whose lock `source` is a registry is compared. `audit` exports the lock with
`--no-emit-workspace`, so the ten workspace packages are locked and never audited; a presence test
that accepted them would pass a record that reaches no advisory at all.

### D4 — The row checks state their types

`assert row["id"] in row["source"]` holds when `source` is one string, because a string contains its
own text, and no clause read `package` as text, so `package = 5` passed. The text fields must now be
non-empty strings and `source` a list of strings.

The policy is not required to hold a record. An empty policy is a legitimate state — the last
advisory is fixed, or its package leaves the lock — and the guard against an unaccepted advisory is
`audit`, which fails when pip-audit reports one and when a record matches no finding. A test that
refused an empty policy would turn that routine cleanup into a code change, and would still prove
nothing about the advisory index, which the test does not read.

## Review findings answered

An independent review of the archived `supply-audit-records` Change reported six findings. Three of
them concern code, and this Change answers them:

| finding                                                                                                                                                                                   | answer                                                                                                                                                                                                                                                                                                                                          |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| The policy was committed ending in a blank line, which `config-quality` and `source-format` refuse                                                                                        | Already repaired by `audit-policy-format` before this Change. Nothing here.                                                                                                                                                                                                                                                                     |
| The archived proposal says "nothing else changes" while the commit also changed this test                                                                                                 | An archived record cannot be edited. What it left out is the type gap below, which this Change repairs; the record's scope text stays the inaccurate account it is.                                                                                                                                                                             |
| An emptied policy, an absent table and a deleted row all pass the row test                                                                                                                | Not repaired in the test, deliberately: `audit` fails when pip-audit reports an advisory no record accepts, and when a record matches no finding, so an absent table or a deleted row fails there when it matters, and an emptied policy is the state that session exists to reach. What this Change adds is D4's row types.                    |
| `source = "PYSEC-2021-876"` and `package = 5` pass the row test                                                                                                                           | Repaired by D4.                                                                                                                                                                                                                                                                                                                                 |
| The archived design's "the same check covers every other package" is not exact: pip-audit prints its success line for a dependency it skipped, and a skipped dependency yields no finding | Partly conceded, and left open rather than asserted. The session decides success with a text marker, while its JSON report carries `skip_reason`, so a skipped dependency is not counted; whether pip-audit still prints the marker when it skips one was not observed, so the archived sentence is read here as an overstatement, not as fact. |
| The archived design leaves `PYSEC-2026-4404` out of its list of advisories with no fixed release                                                                                          | This Change did not read the advisory again, so the archived verdict stands as it was written, and the removal does not turn on it: a fixed release would have justified removing the record too.                                                                                                                                               |

## Risks / Trade-offs

- **A package reached only through an extra might be absent from `uv.lock`.** It is not: uv locks
  every resolution the workspace can install, extras included, which is how `orjson` sat in the lock
  while `prefect` 3.9.7 depended on it. The four records that prompted this test named a package that
  had left, not one that never arrived.
- **A row for a package the lock carries and pip-audit never reports.** This test accepts it, and the
  `audit` session removes it as stale. Both statements are true, and neither hides the other.
- **A row naming a workspace package.** The lock carries the ten workspace packages, and
  `--no-emit-workspace` keeps them out of what pip-audit reads. The test compares registry packages
  only, so naming one fails here instead of passing a presence check that guarantees nothing.
- **The lock grows.** The test reads all of it on every run of the file. That is a file read in a
  unit test, and the lock is already read by other checks in the same sessions.

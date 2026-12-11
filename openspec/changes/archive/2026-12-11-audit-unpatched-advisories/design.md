# Design: Unpatched Advisories

## Context

`noxfile.py`'s `audit` session exports every locked requirement, runs `pip-audit` against the PyPI
advisory database, and judges the result against `.config/checks/pip-audit/policy.toml`. Each
`[[exception]]` names one advisory id on one package and passes `judge_exceptions` only when a
finding carries that id on that package, the review date has not passed, and no other package
carries the id.

That shape fits an advisory the project is not exposed to. It does not fit one with no fixed
release: no lock can repair it, and the four `orjson` advisories do affect the locked release.

## Goals / Non-Goals

Goals: the audit stays red on a finding that a lock can repair, and a finding no release repairs
passes only through a record that states the exposure, the condition that clears it and a review
date, and that fails the moment the record stops matching the finding.

Non-goals: removing `prefect`, changing the lock, or widening what a proof accepts beyond the audit.

## Decisions

### D1 — Two kinds of record, decided by whether the locked package is affected

`pip-audit` reports `fix_versions` per finding. A finding with any fixed release is a defect in the
lock: it is repaired there and recorded in neither table, and both judges now fail on a recorded
advisory that a release fixes. Of the findings with no fixed release, one that does not affect the
locked package stays an `[[exception]]`; one that does is recorded in a second table. A finding with no fixed
release is recorded in a second table, `[[unpatched]]`, one advisory id on one package per row as
in `[[exception]]`, with the scope of the exposure, the condition that clears it and a review date.

### D2 — The record must state exposure, not absence of exposure

An `[[exception]]` says the package we lock is not affected. An `[[unpatched]]` entry says the
opposite: the locked release is affected, the exposure is bounded to a named consumer, and the
entry clears when a release is published. The judge refuses an entry that matches no finding on its
package, whose advisory a release fixes, whose advisory another package also carries, or whose
review date has passed; the policy test requires its id among its `source` ids.

### D3 — The scope names how the repository reaches the package

`orjson` reaches the lock only through `prefect`, which `di-effect-orchestration[prefect]` declares as
an extra; the repository's code reaches it through `prefect`, not by importing it. The scope says
that, so a reader can see which consumer carries the risk. It is not a claim of safety: the audit
exports every extra, and the examples build a Prefect flow. The condition that clears the record is
a release that fixes the four advisories, after which the lock refresh removes it.

### D4 — The session's verdict is one pure function

The session hides every recorded id from pip-audit's own verdict, so only the judges refuse a
recorded advisory that a release fixes or a stale record. `judge_policy` composes both judges and
`recorded_ids` gives the ids the session hides; the session calls both and does nothing else with
the policy, so a test that calls them proves the wiring the proof runs.

## Risks / Trade-offs

- **A record can hide a real defect.** It cannot hide an advisory a lock can repair, because that
  path still fails; and it fails on its own review date and when the ids no longer match.
- **The review date is the real guard.** A late review leaves a known-bad release accepted. Seven
  days keeps that window short, and the audit reports every applied record on each run.

## Migration Plan

None: the policy file gains a table and one rule; no lock, code path or consumer changes.

# Proposal: CI Mdformat Push Closure

---

## Why

The first `dev/master` push attempt for the CI surface convergence batch reached full pre-push
policy and exposed one archived OpenSpec proposal with Markdown formatter drift:
`openspec/changes/archive/2026-05-29-ci-optional-pydantic-pip-retry/proposal.md`.

The failing gate is a real closeout blocker. It is not a hosted runner failure and does not justify
new policy, new CI topology, or another skill surface.

---

## What Changes

In scope:

- Normalize the archived proposal with the repository Markdown formatter.
- Re-run the minimal docs and policy gates needed to prove the push blocker is closed.

Out of scope:

- Changing live OpenSpec capability text.
- Rewriting historical archive content beyond formatter-owned whitespace.
- Adding another CI or documentation governance mechanism.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-lane-execution`: subject=strict-quality-audit; reuse=extend; change=protected publication
  strict quality audit coverage explicitly includes archived OpenSpec Markdown format drift so push
  blockers are classified before remote mutation.

---

## Impact

- Affected docs:

  - `openspec/changes/archive/2026-05-29-ci-optional-pydantic-pip-retry/proposal.md`

- Risks:

  - Low. The change is formatter-owned whitespace in an archived proposal surfaced by full pre-push
    policy.

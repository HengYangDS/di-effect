# Design: CI Evidence Published Ref Scope

---

## Context

Hosted CI proves remote publication state, not unpublished local branch state. `skill-scan` is local
and read-only, so it should not fetch remote refs. It can, however, compare retained CI evidence
with the remote-tracking refs already available in the checkout.

---

## Goals / Non-Goals

**Goals:**

- Keep CI freshness evidence tied to published branch state.
- Avoid a pre-push circular dependency.
- Preserve `dev` and `master` as report-facing public branch labels.

**Non-Goals:**

- Do not add network calls to `skill-scan`.
- Do not alter CI evidence capture.
- Do not broaden module dependency contracts.

---

## Decisions

- Resolve `origin/dev` and `origin/master` for freshness expectations.
- Return those SHAs under report labels `dev` and `master`.
- Skip a ref when the remote-tracking ref cannot be resolved locally.

---

## Risks / Trade-offs

- Risk: stale remote-tracking refs can delay a freshness residual until the local checkout observes
  the remote update. Mitigation: push/CI closeout already observes GitLab directly and evidence
  capture records the provider state; scanner freshness remains a retained-evidence check, not a
  network observer.

---

## Open Questions

- None.

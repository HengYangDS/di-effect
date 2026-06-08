# Design: Temporal UI Version Policy

---

## Context

`di-effect repo check runtime temporal governance` validates the Temporal Compose runtime by looking
for an explicit set of required image tokens. The Compose file is the tracked runtime surface, while
the governance check prevents image drift or reintroduction of retired Temporal setup patterns.

The current Compose file already declares `temporalio/ui:2.51.0`. The policy inventory still
declared `temporalio/ui:2.50.0`, so the gate failed on a current runtime surface.

---

## Decision

Keep the explicit image-token contract and update only the UI image requirement to
`temporalio/ui:2.51.0`. Add a focused unit test around `_check_temporal_compose_version_policy` so
future version bumps require the policy inventory and tests to move together.

---

## Alternatives Rejected

- Removing the UI image from the required inventory: rejected because that would weaken the
  governance check.
- Reading required images dynamically from Compose: rejected because the policy check is meant to
  catch drift against the intended pinned runtime inventory, not merely echo the file under test.

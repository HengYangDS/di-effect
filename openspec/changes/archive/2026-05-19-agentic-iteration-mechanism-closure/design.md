# Design: agentic-iteration-mechanism-closure

## Effective Readiness

Promotion-readiness remains fail-closed when checks are not run. The execution capsule now derives a
separate effective state from the fail-closed payload plus the latest bounded proof ref:

- `fresh-ready`: a fresh matching proof passed, or the current checked payload is ready.
- `fresh-blocked`: a fresh matching proof exists but recorded blockers remain.
- `stale-proof`: a proof exists but no longer matches the current publication state.
- `not-run`: no fresh proof exists and the only known blocker is that strict checks were not run.
- `blocked`: any other blocker requires repair before promotion.

This keeps the proof semantics strict while making the agent-facing capsule readable.

## Local Setup Posture

Promotion-readiness already owns the strict publication gate graph. The same payload now reports
local setup posture from read-only filesystem observation:

- host environment readiness and auxiliary issues;
- generated artifact sinks under `var/artifacts`;
- promotion proof sink;
- report root presence.

Missing local setup surfaces remain advisory unless their corresponding strict gate fails. The
payload only suggests repo-owned repair commands; it does not execute bootstrap commands.

## Gate Graph

The handoff recovery contract is promoted into the shared promotion-readiness graph because it has
repeatedly appeared as a late policy artifact repair. This does not create a second authority: the
existing command-plane generator and control-plane checker remain the implementation surfaces.

## Taxonomy Boundary

The mechanism is current-LTS iteration infrastructure. OpenSpec version upgrades, post-LTS design
packs, and target backend execution remain separately classified deferred work.

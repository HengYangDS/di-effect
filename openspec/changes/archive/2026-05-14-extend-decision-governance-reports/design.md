# Design: Extend Decision Governance Reports

## Overview

The design keeps all new capability inside the existing decision-record owners:

- graph extraction remains in `decision_automation.graph`;
- read models remain in `decisions.lifecycle.reporting`;
- authority-family checks remain in `record_family.boundary`;
- authoring dry-run presentation remains in the local text transaction helper.

This avoids a second ADR/DEC mechanism while adding the requested review lenses.

## Decisions

1. Command references become derived graph edges. This makes command-surface traceability queryable
   by the same `trace` command that already owns package, spec, evidence, registry, and supersession
   edges.
1. Staleness and drift are reports, not blocking gates by default. They are early-warning surfaces.
   The drift report can fail with `--fail-on-findings`, but normal reporting remains
   review-oriented.
1. The spot-check command uses a fixed high-authority sample by default. The default sample covers
   ADR-038 through ADR-041 and DEC-009 through DEC-011 because, as of 2026-05-14, these records
   define the repository architecture/process boundary most likely to affect future work.
1. Evidence bundles are local evidence, not tracked truth. The bundle records commands, artifact
   drift, trace samples, and latest ledger events under `var/evidence/` for local closeout review.
1. Authority-overlap detection is conservative. A record fails only when title, scope, or decision
   text contains multiple other-family authority terms and no own-family terms. Legitimate DEC
   wording such as architecture modeling plus tooling remains valid because the owning
   process/tooling terms are explicit.

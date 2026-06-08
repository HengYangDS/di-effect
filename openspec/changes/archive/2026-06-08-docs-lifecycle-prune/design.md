# Design: Docs Lifecycle Prune

---

## Context

The repository already has the right high-level documentation architecture: Tao for judgment,
OpenSpec for live behavior, ADR/DEC for durable decisions, guides and operations for accepted use,
studies for research, archives for evidence, and generated artifacts for projection. Residue appears
when a historical packet keeps enough surface area to look actionable after its owner has moved.

The cleanup has to preserve three facts at once:

1. Historical evidence can be valuable.
1. Not every historical file is valuable enough to remain tracked.
1. Redirect metadata is still an active compatibility mechanism, but stale redirect rows should not
   outlive both their source and their target.

---

## Selection Rule

The change uses an evidence-value rule rather than an age rule.

| Candidate            | Keep when                                                                | Delete or prune when                                                                |
| -------------------- | ------------------------------------------------------------------------ | ----------------------------------------------------------------------------------- |
| Historical doc       | it explains a current authority boundary or irreversible decision        | it is only an obsolete template, cadence artifact, or duplicate log                 |
| Planning archive     | it preserves a packet family with current trace value                    | its facts were fully extracted and the archive policy names git history as recovery |
| Redirect entry       | source compatibility still routes to an existing current/evidence target | both source and target are retired, or the target no longer exists                  |
| Generated projection | it is reproducible from owner inputs                                     | never hand-edit as source truth                                                     |

This keeps the system DRY and SSOT-compliant without pretending that every old path deserves a
permanent compatibility contract.

---

## Redirect Judgment

`docs/_meta/redirects.toml` is not obsolete. It is consumed by DocOS registry synchronization,
semantic link normalization, content checks, and governance checks. Removing the file would remove a
real compatibility authority surface.

The obsolete part is individual redirect rows whose targets no longer exist. Those rows become
misleading because humans and agents cannot resolve them to current authority. The correct repair is
row-level pruning or retargeting:

- retarget old PIT/CDC and metrics aggregation prefixes to existing owner surfaces;
- delete retired `us-equity-stat-arb` study translations because the studies archive now declares
  that retired research corpora are recovered through git history only.

---

## Deletion Judgment

`bp-018-weekly-run-mode-report-template.md` is deleted because it is a sealed weekly report template
that adds no unique authority beyond the retained non-cadence explanation in `bp-017` and the
problem-triggered handoff plan in `bp-021`. Keeping the template makes obsolete cadence reporting
more discoverable than it should be.

`bp-017` and `bp-019` remain because they explain why fixed cadence operations were retired and
provide bounded historical evidence for the current problem-triggered model.

---

## Debt Ledger

The new debt ledger is an operations document, not a new lifecycle state. It records current scan
facts, the decision for each finding class, and the next legal owner. That lets future cleanups
continue from a fact base instead of rediscovering the same findings.

---

## Risks / Trade-offs

- Some historical readers may expect the weekly template path. That path was already archived and
  superseded; preserving it through a redirect would keep the obsolete template alive as a target.
- Rebalance findings remain because large authoritative documents should not be split during a
  deletion-focused cleanup. The ledger records them for future owner-led work.
- Redirect anchors are compatibility hints for humans. Agents should continue to rely on stable
  paths, registry entries, and generated manifests rather than old aliases.

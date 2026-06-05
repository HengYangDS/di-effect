# Design: OpenSpec SDD Control Plane Audit Evidence

---

## Boundary Model

The report is a projection over existing repository truth:

- mutable truth rows point at live specs, capability-local profiles, dynamic facet policy, active
  changes, and archive history
- derived projection rows point at generated taxonomy, routing-signal, and profile-repair surfaces
- validation gate rows point at command-plane identities for existing OpenSpec checks and official
  validation commands
- residual review rows describe known residue classes without claiming repair authority

This keeps the audit useful for SDD review while avoiding a new mutable registry. The row inventory
is intentionally small and explicit because the boundary classes are a governance contract rather
than a discovered filesystem crawl.

## Runtime Shape

The command follows the existing OpenSpec report pattern:

- Typer CLI leaf under the command plane
- host-env reexec with forwarded runtime controls
- canonical JSON and Markdown artifact paths from `OPENSPEC_ARTIFACTS`
- pure payload and Markdown helpers that tests can call without invoking the CLI

The report command always exits successfully when it can write the artifacts. It is evidence, not a
gate. Existing gates remain responsible for failing stale taxonomy, invalid proposals, bad artifact
paths, live-spec drift, archive layout violations, and official OpenSpec errors.

## Traceability

Every row carries either a repo-relative `path` or a public `command`. Commands are built through
the command-plane registry helper so display text follows the tracked registry rather than a local
string copy.

# Design

## Context

See `proposal.md` — Why. What shapes the approach:

- The policy's header and its two judges state one contract: a record applies while a finding on the
  locked package carries its id. `judge_unpatched` fails on a record that matches no finding, and the
  session reports every record it applied.
- `recorded_ids` passes every recorded id to pip-audit as `--ignore-vuln`. A record therefore does
  double duty: it accepts an exposure, and it makes pip-audit's own report readable. A record whose
  package is gone sits in that list hiding nothing, and the session still refuses it.

## Goals / Non-Goals

**Goals:**

- The `audit` session passes on the lock the supply refresh resolved, with no record whose package
  the lock no longer carries.

**Non-Goals:**

- Keeping the four advisories ready for a future lock that brings `orjson` back.
- Re-reading whether a release fixes them.

## Decisions

### D1 — A record states an exposure of what the lock carries, so it goes with the package

Keeping the records would turn the table into a list of advisories to remember rather than an
acceptance of what the lock contains, and the judges would have to tell a package that left from a
misspelled one. Removal keeps one meaning per record. If a later lock reaches `orjson` again, the
audit fails on the fresh finding, and the records return with a new `recorded` date and a scope that
names how the package arrives.

### D2 — The advisories are still unpatched upstream

Read on 2026-12-14: OSV still carries `last_affected` 3.13.0 on `PYSEC-2026-4403`, `-4405` and
`-4406`, and none of the four names a fixed release. The removal states that the repository no
longer reaches `orjson`, not that the advisories were repaired.

### D3 — The repair is its own Change

The supply refresh is archived, so it covers no path and its record is closed. The requirement this
repair satisfies does not change, so this Change declares no spec delta.

## Risks / Trade-offs

- **An `orjson` finding could pass unrecorded in a later lock.** It cannot: the `audit` session
  fails whenever its `--ignore-vuln` run does not report `No known vulnerabilities found`, and
  removal only shortens that list. The same check covers every other package.

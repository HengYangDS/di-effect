# Proposal: Support Python 3.14 And No Earlier Release

## Why

The owner set the supported range of this repository on 2026-12-04: Python 3.14 is the floor, the
ceiling stays below 3.15, and the ceiling may be raised later. Today every package declares
`>=3.12,<3.15`, the toolchain installs 3.12 and 3.13 beside 3.14, and the test tree runs three
times. The repository supports three releases it no longer means to support, and each of them costs
a toolchain entry, a session and a lockfile resolution.

## What Changes

- Every package manifest declares `requires-python = ">=3.14,<3.15"`.
- The toolchain installs Python 3.14 alone; `tests-3.12` and `tests-3.13` leave, `tests-3.14`
  stays, and `mise run check` runs `tests-3.14`.
- The toolchain binds ETHOS 0.2.0-beta.14 in place of 0.2.0-beta.12. It carries OpenSpec 2.3.0, the
  latest stable release, where 0.2.0-beta.12 carries 2.0.0; and its paradigm admits a configuration
  file kept at its tool's canonical path, which the earlier releases reported as a foreign carrier,
  and which the lint and type configurations this Change edits are. The GitHub workflow, a
  projection of ETHOS's CI model, is regenerated in the same lane.
- The matrix gate, which ran the test tree on every declared interpreter but the first, leaves:
  ETHOS's behaviour gate runs it on the first, now the only one.
- The code releases the urllib error responses it discards. Python 3.14 warns when such a response
  is collected unclosed, and the behaviour gate runs with warnings as errors.
- Ruff targets `py314` and ty checks against 3.14.
- Two runtime constants follow the floor: the optional catalog's minimum Python and the data
  platform's target floor.
- The three requirements that name the range or the epoch are restated, and the documents that
  state current support follow; the changelog gains the entry.
- DR-0032, which rules the floor, is amended. The compatibility notes of earlier records that say
  "Python 3.12 is the runtime floor" describe the range at their date and stay as written.
- The code stops writing for earlier releases. Ruff's `UP` rules at `py314` remove the 257 quoted
  annotations and default type arguments that only an older target needed, and the runtime takes
  two APIs that 3.14 alone has: `annotationlib` reads annotations without evaluating them, so an
  unresolved forward reference no longer falls through `__annotations__`, and `uuid.uuid7` makes
  the event and correlation identifiers sort by time.

Product behaviour changes in one respect: the identifiers the core and the adapters generate become
time-ordered, and their shape is otherwise the same 32 hexadecimal characters.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `package-isolation`: the supported Python range and the versions the test suite exercises.
- `layer-direction`: the runtime floor named in the scenario that keeps compatibility namespaces
  absent.
- `pipeline-ir`: the epoch named in the scenario that treats the pipeline IR as the proof point.

## Impact

- Ten package manifests, the toolchain and its lock, the Nox sessions, the behaviour gate's
  declaration, two lint and type configurations, two runtime constants, one scaffold template,
  three specs, the README, `AGENTS.md`, `CONTRIBUTING.md`, the guides, four example notebooks, the
  changelog and DR-0032.
- `uv.lock` is re-resolved for the narrower range.
- A developer or consumer on 3.12 or 3.13 loses support: the manifests refuse the install.

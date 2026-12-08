# Design

## Context

See `proposal.md` — Why, and `specs/package-isolation/spec.md` for the obligation. What shapes the
approach:

- The root already declares `exclude-newer = "24 hours"` under `[tool.uv]`, and its comment says the
  lock is relocked in the same commit that changes a declaration. The cooldown is therefore a
  resolver setting, not a step someone remembers.
- Mise declares `minimum_release_age = "24h"` and `locked = true`, so a tool pin is checked against
  a lock file the product owns.
- The declared requirement strings are floors (`>=`). They describe what the code needs, not what
  the lock resolved, which is why a lock upgrade does not rewrite any of them.
- Every package module is imported by something: a scan of `packages/**/src` against every package
  and test file found no module that nothing mentions.

## Goals / Non-Goals

**Goals:**

- The lock, the tool pins and the CI action pins each name the latest stable release outside the
  cooldown.
- One rule, stated once, that a later refresh can be checked against instead of re-derived.

**Non-Goals:**

- Raising a declared floor. A floor is a statement about what the code needs; nothing here proved a
  need for a newer one, and three of them (`duckdb`, the adapters floors) moved last change on
  evidence.
- Removing "parallel implementations" by deleting modules. The scan found no unreachable module, so
  what remains is a design question — which of several deliberate paths should merge — and a design
  question needs a named owner and evidence, not a supply refresh.
- Changing the ETHOS runtime pin. It is a pre-release the governance tool owns, not a stable
  library this repository chooses.

## Decisions

### D1 — The cooldown is the resolver's, not a checklist

`exclude-newer = "24 hours"` makes the 24-hour rule part of every resolution, so a package published
minutes ago cannot enter the lock by being asked for by name. Verified by two resolutions: with the 24-hour window the lock moved 56 packages, and with the
window widened to one hour eight further releases appeared (altair, boto3, botocore, httpcore2,
httpx2, hypothesis, python-slugify, uvicorn). Those eight are exactly what the cooldown holds
back, so the lock sits at the newest release the rule allows rather than at whatever was asked
for.

*Alternative considered:* pin each package to an exact version after checking its date. Rejected:
it turns one resolver setting into sixty hand-maintained facts that go stale immediately.

### D2 — Floors stay floors

The upgrade changes `uv.lock` and nothing in a `dependencies` list. A floor raised without evidence
narrows what consumers may install for no reason the code can show.

*Alternative considered:* raise every floor to the version the lock resolved. Rejected: it would
make `di-effect-data` uninstallable beside an older `polars` for no demonstrated need, and it
converts a compatibility statement into a snapshot of today.

### D3 — What "remove compatibility with the old" turned out to be

The instruction asks for the old compatibility to be removed. Searched: `sys.version_info`,
`pydantic.v1`, `typing_extensions`, `try: import` fallbacks and the words *legacy*, *backwards
compatibility* and *shim* across every package. The only `deprecated` matches are a resource
catalog's own `deprecated` flag, which is data, not code for an older library.

So this change deletes nothing on that account: there is no branch that exists for an older version.
The compatibility the instruction targets has already left the tree. Stating that here is the honest
result of the search, and it is falsifiable by the same search.

### D4 — Parallel implementations are a separate decision

Three parallel paths exist on purpose, and each is a design choice with an owner:

- `io/storage/delta.py` and `io/storage/ducklake.py`: one per storage format, by design.
- A per-package `<domain>/integrations/registry.py` in five packages: each binds the shared package
  catalog to its own dependency ids, which is how `package-isolation` keeps one catalog record.
- The SQL builders and the ORM path in `di-effect-adapters`: one writes statements, the other hands
  a statement to a driver.

A scan of every public name a package defines found three duplicated names and no duplicate
implementation: `compiler/spec_plan.py` declares the protocols that `injector/plan_ops/`
implements, the two cursor helpers serve different drivers, and each per-domain registry binds
its own ids. None of them is unreachable, and choosing which should go changes what a consumer
imports. That is a
contract change, so it is named here and left for the owner's decision rather than folded into a
supply refresh.

### D5 — A generated action pin belongs to its projection's owner

The workflow's three `uses:` lines are not declared in this repository. `.config/ci/pipeline.cue`
only names the installed verification, `.config/ci/verification.toml` declares `mise_version`, and
the pins themselves sit in the ETHOS template's `.config/ci/verification.cue`, which the projection
policy names as `common`. Measured against each action's releases: `actions/checkout` v7.0.1 and
`actions/upload-artifact` v7.0.2 each name their latest release's commit, while `jdx/mise-action` is
pinned to v5.2.7's commit although v5.5.0 is outside the cooldown and v5.6.0 is inside it. A hand
edit of the generated file is refused as `generated_projection_drift`, and it would be the wrong
repair anyway: the next projection would overwrite it.

So the obligation this repository can bear is to verify each pin and report the divergence to the
owner of the template, not to move it. The requirement states that boundary as its own scenario, so
a later reader who finds the pin behind knows it is a reported gap with an owner rather than an
unguarded violation.

*Alternative considered:* stop generating the workflow and own it here. Rejected: `source-integrity`
proves the generated file equals what the policy compiles to, so leaving the projection would trade
one pin for a permanent proof failure.

## Risks / Trade-offs

- **A minor release can change behaviour.** 56 packages move at once, and the suite is the only
  thing that can say whether any of them did. → The full proof runs on the exact lock; a failure
  names the package because the upgrade is one commit and one version move per package.
- **A newer release may be pulled for a reason nobody recorded.** → The lock records the resolved
  versions and their hashes; a later reader can diff one commit.
- **The cooldown defers a fix.** A release that fixes a defect waits 24 hours. → That is the
  owner's declared trade-off, and the repository's own floor still wins where it is stricter.

## Migration Plan

One commit: `uv.lock`, the two Mise files, the CI workflow and the lock-file metadata. Rollback is
reverting that commit; no data or deployed state changes.

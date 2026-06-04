# Design: Pydantic Optional Boundary Proof

---

## Context

The repository already separates three concerns:

- `di-effect-stdlib[pydantic]` owns the optional Pydantic integration surface.
- `.config/tooling/repo/optional_dependencies.toml` owns promotion requirements and lock-family
  policy.
- Optional Pydantic profile locks prove larger vendor stacks in isolated lanes.

The prior boundary proof makes a below-floor profile lock legal only through a named exception. The
missing invariant is that the exception must remain consumed by the exact matching lock. Otherwise a
policy exception can become a dormant allowance after the upstream cap disappears.

## Decisions

### Keep the existing authority

No new dependency policy file is introduced. The checker continues to bind
`.config/tooling/repo/optional_dependencies.toml` and evaluate generated optional lockfiles.

### Treat exceptions as active proof, not inventory

For every `profile_floor_exception`, the checker resolves the matching profile lock and evaluates
the actual locked packages. The exception is invalid when:

- no matching profile lock exists;
- the exception group is not a profile lock group;
- the matching lock pins Pydantic at or above the base floor;
- the matching lock pins a below-floor Pydantic version outside the exception prefix;
- the matching lock does not include the exception dependency.

The existing below-floor profile check still fails profiles that lack a matching exception.

### Avoid lockfile churn

The current governance profile remains below the base floor because stable `openmetadata-ingestion`
still caps Pydantic below the repo-owned base floor. This change proves the exception boundary
rather than forcing an unsatisfied dependency update.

## Rejected Alternatives

- **Leave stale exceptions to manual review.** That repeats the failure mode: exceptions are policy
  permissions and need machine proof.
- **Move exceptions into lockfile comments.** Lockfiles are generated artifacts; policy ownership
  belongs in the optional dependency authority.
- **Promote Pydantic to mandatory.** The promotion gates have not produced the required invariant,
  import-baseline, and dependency-impact evidence.

## Proof

Focused proof:

- optional dependency policy tests;
- `di-effect repo check dependencies optional-extras`;
- `di-effect repo check dependencies optional-usage`;
- `di-effect repo check config ci-runtime-policy`.

Closeout proof also runs OpenSpec, docs, layout, skill, and policy gates before archive and
closeout.

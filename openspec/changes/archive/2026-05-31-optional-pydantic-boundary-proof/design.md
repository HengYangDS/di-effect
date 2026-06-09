# Design: Optional Pydantic Boundary Proof

---

## Context

The repository has three distinct Pydantic concerns:

- `di-effect-stdlib[pydantic]` is the repo-owned optional integration surface.
- Optional profile locks prove that larger vendor stacks can install in isolated CI smoke lanes.
- `.config/tooling/repo/optional_dependencies.toml` owns the decision that Pydantic stays optional
  until promotion has invariant, import-baseline, and dependency impact proof.

The missing mechanism is a lock-family policy that connects those concerns without pretending every
vendor profile can immediately satisfy the repo-owned Pydantic floor.

## Decisions

### Keep Pydantic optional

No live core invariant requires mandatory Pydantic. The owner package remains `di-effect-stdlib`,
the extra remains `pydantic`, and the validator contract remains Pydantic `model_validate`.

### Split base floor from vendor profile family

The base optional lock must include Pydantic at or above the repo-owned floor, `2.13.4`. Profile
locks must stay in the Pydantic runtime family. A profile lock below the base floor is allowed
only through a named exception that identifies the upstream dependency imposing the cap.

### Make the governance profile exception explicit

The resolver reports that stable `openmetadata-ingestion==1.12.9.0` requires
`pydantic>=2.7.0,<2.12`, so on 2026-05-31 `requirements-optional-pydantic-governance.lock` could not
use `pydantic>=2.13.4` without enabling prereleases or removing the vendor profile. The policy
therefore declares one exception for `optional-pydantic-governance`, tied to
`openmetadata-ingestion`, with an expiry condition: remove or revise it when a stable upstream
release supports the base floor.

## Rejected Alternatives

- **Force `pydantic>=2.13.4` into every profile lock.** The current stable governance profile is
  unsatisfiable because of `openmetadata-ingestion`.
- **Ignore profile lock Pydantic versions.** That hides a real runtime boundary and lets version-suffixed optional Pydantic
  or stale Pydantic caps re-enter silently.
- **Create a new dependency policy file.** Optional dependency posture already has an authority;
  extending it keeps the decision in one owner.
- **Promote Pydantic to mandatory.** The promotion prerequisites are not met.

## Proof

Focused proof:

- optional dependency policy tests;
- CI runtime policy tests;
- `di-effect repo check config ci-runtime-policy`;
- `di-effect repo check dependencies optional-extras`;
- `di-effect repo check dependencies optional-usage`.

Closeout proof also runs OpenSpec, docs, layout, skill, and changed-scope policy gates.

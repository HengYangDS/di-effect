# Design: tao-aligned-system-convergence

---

## Decisions

### Four-anchor projection

The new projection is read-only and additive. It lives in the existing execution capsule because the
capsule already owns bounded continuation context. It does not introduce a new command, storage
authority, or hidden scheduler.

The projection names the four anchors from Tao and treats DI, Effect, OpenSpec, capability packs,
proof lanes, and capsules as derived grammar. This keeps the model aligned with
`tao -> subject -> contract -> ir -> transition -> inscription -> chronicle -> evolve`.

### Coordinate taxonomy

Taxonomy remains owned by capability-local `capability.toml` and live spec paths. The coordinate
model is a derived projection with four axes:

- `subject_kind`
- `rail`
- `lifecycle_stage`
- `evidence_state`

These axes classify current work without creating a second owner layer.

### Subject closure rows

The projection derives a small row set from already-owned sources:

- governance transition readiness;
- capability transition readiness;
- extraction terminal/deferred ledgers;
- promotion readiness and latest proof.

Rows include owner refs, proof refs, coordinate values, and next evidence posture. They are
continuation cards, not durable facts.

### Single gate graph posture

Promotion readiness already owns the strict-promotion gate graph and now includes full policy. The
Tao convergence projection exposes that graph as stage-projected: task closeout, publication, and
strict push are projections over the same gate family rather than separate policies.

### OpenSpec upgrade boundary

OpenSpec upgrade remains a governed future transition. The current payload can report the decision
rule and required evaluation surfaces, but it must not claim an upgrade or require a new OpenSpec
runtime version in current LTS.

## Rollback

Rollback is one commit revert. All changes are additive read-only projections and generated taxonomy
README updates. Reverting removes the capsule field and taxonomy coordinate section without touching
current capability, governance, or extraction corpus owner truth.

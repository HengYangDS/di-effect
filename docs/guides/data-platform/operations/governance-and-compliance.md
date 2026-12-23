---
subject: di-effect:guides:data-platform:operations:governance-and-compliance
role: how-to
state: canonical
relations:
  part_of: README.md
---

# Data Platform - Operations - Governance and Compliance

The kit lets a pipeline carry governance metadata and validates it. It does not approve changes, run
canaries, roll back, reconcile, retain or delete data, review access or gate exports. Those are
processes of the organization that operates a platform. This page first lists what the kit does,
then gives a short target practice for the operator.

---

## What the Kit Does Today

The [policy registry][registry-policy] defines the keys below with a scope and a type. Validation
rejects a wrong type or scope, and under `strict=True` an unregistered key ([DSL Core](../dsl.md)).
Beyond that, the kit does only what the right-hand column says.

| Keys                                                       | What the kit does with them                                                                      |
| ---------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| `schema.name`, `schema.version`                            | copied into the data map snapshot and the BI contract artifact                                   |
| `schema.compatibility`, `schema.format`, `schema.registry` | validated only; no compatibility check exists                                                    |
| `quality.checks`, `quality.severity`, `quality.profile`    | validated only; a step runs the checks itself ([Governance and Observability][guide-governance]) |
| `release.version`                                          | required when a `ds://` dataset is declared; copied into snapshots and orchestrator projections  |
| `catalog.owner`, `catalog.tier`, `ownership.team`          | copied into the data map snapshot and the governance payload of a compiled orchestration plan    |
| `audit.sink`                                               | named by the validation profile `governance`, with `ownership.team`; copied into projections     |
| `governance.classification`, `governance.region`           | copied into the data map snapshot                                                                |
| `governance.redact_keys`                                   | read by `redact_from_metadata`, which masks those keys in records it is given                    |
| `governance.legal_hold`                                    | validated only; nothing holds or deletes data                                                    |
| `lifecycle.retention_days`, `lifecycle.archive_uri`        | `lifecycle.retention_days` must be positive; nothing deletes or archives data                    |
| `canary.*`, `rollback.*`                                   | validated only; nothing runs a canary or a rollback                                              |

The profile `governance` names `audit.sink` and `ownership.team` as required. A missing one is a
warning, and an error under `strict=True`. A pipeline without metadata is checked against the
profile like any other, and a key whose value is blank counts as missing.

```python
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step
from di_effect_data.pipeline.plan.compiler import compile_pipeline


@step
def extract() -> list[dict[str, object]]:
    return []


spec = pipeline("orders", metadata={"catalog.owner": "data-platform"}).steps(extract).build()
warnings = [issue.key for issue in spec.validate(profile="governance")]
assert warnings == ["audit.sink", "ownership.team"]

try:
    compile_pipeline(spec, profile="governance", strict=True)
except ValueError as error:
    assert "audit.sink" in str(error)
else:
    raise AssertionError("strict compilation must refuse the missing keys")
```

The kit does not enforce access, and its access modules have left the product
([DR-0051](../../../decisions/dr-0051-the-kit-describes-data-and-does-not-enforce-access.md)). See
[Governance and Observability][guide-governance] for the redaction and audit helpers.

---

## Target Practice for the Operator

Everything in this section is target practice. The kit implements none of it; it is a checklist for
a team that adds these processes around the kit.

Target change flow for a dataset contract:

1. Propose a new `schema.version` and state its compatibility.
1. Validate the change against a copy of production data in a test environment.
1. Promote with `release.version` pinned, on a bounded window first.
1. Roll back by pinning the previous `release.version` when the window shows a regression.
1. Retire the old version after an agreed period.

Target compatibility rules:

| Change        | Target rule                                 |
| ------------- | ------------------------------------------- |
| Add a column  | allowed with a default value                |
| Widen a type  | allowed after a bounded trial               |
| Remove column | not allowed in place; publish a new version |
| Narrow a type | not allowed in place; publish a new version |

Target checks before promotion (the kit has `row_count`, `schema`, `drift_psi` and `drift_ks` built
in; the others are for the operator to write):

| Check              | Purpose                                |
| ------------------ | -------------------------------------- |
| schema and version | the output matches the declared schema |
| row count          | volume stays within its bounds         |
| null ratio         | critical fields are filled             |
| key uniqueness     | the primary key holds                  |
| time order         | timestamps do not go backwards         |
| point-in-time gaps | the history has no gap                 |

Target reconciliation after a change or a recovery:

- Compare row counts and checksums by partition between the layers.
- Compare a replay with the live result for the same `backfill.window`.
- Record the result with the `release.version` of the run.

A dataset keeps its identifier when it is renamed; a merge or a split creates new identifiers. This
too is target practice: the kit has no alias mechanism.

[guide-governance]: ../governance-observability.md
[registry-policy]: ../../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml

# Proposal: Remove The Access Model That The Kit Does Not Enforce

## Why

DR-0051 records the owner's decision of 2026-11-15: the data-platform kit describes data and emits
metadata, and it does not enforce access. The governance package still holds an access model that no
package calls: a rule, a policy and a decision with two evaluation functions, and a data-map view that
returns fields by one of three fixed roles with an access event for each dataset. Two examples and two
test modules are their only callers, and no accepted requirement names them.

Left in place they mislead. A caller that reads `AccessPolicy` and the roles `viewer`, `owner` and
`auditor` takes the kit for an enforcement point, and the governance guide described masks, policy versions
and an access-request lifecycle that the code never had. The study behind the record,
`docs/research/role-and-access-model.md`, found that on a snapshot the product itself writes the three
roles differ in two fields, and that OpenMetadata, which DR-0050 selected as the data map, decides who sees
an entry on its own API.

The owner admitted it on 2026-11-28. It is the first of five admitted Changes, in the order that the
maintainer proposed and the owner admitted on 2026-11-28 (decision 21 of
`docs/research/ruling-and-code-differences/decisions-14-to-22.md`): this one, the groups of
`ruling-and-code-repairs`, `dolphindb-adapter-repairs`, `data-platform-companion-services`, and
`decision-record-amendments` last. Its design and tasks were written on 2026-11-29, when its work began.
The maintainer amended it that day under the owner's delegation, subject to the owner's veto: its design
found that the catalog example is the only consumer of three kept builders, so the example stays without
its access part, and it counts two test modules that import the access model (DR-0051 and the study counted
three on 2026-11-15; the integration test of the examples asserts on their output and imports none of it).

## What Changes

- **BREAKING** `di_effect_governance.policy.access` and `di_effect_governance.policy.access_decision`
  are removed: the access rule, the policy, the decision and the functions that evaluate them.
- **BREAKING** `di_effect_governance.lineage.data_map` is removed: the data-map view with its roles, its
  field prefixes and its access events. The data-map snapshot of `di-effect-data` stays.
- **BREAKING** The metadata keys `access.role`, `access.actor` and `access.env` leave the metadata
  registry, whose version becomes 2.0.0: a role declared in pipeline metadata is not an identity.
- The catalog example loses its access part and is renamed `catalog_governance.py` after what it still
  shows; the compliance example keeps its redaction and its audit events and loses its access check. Its
  first form said that the catalog example leaves.
- Redaction and the audit builder stay as they are, described as utilities for the kit's own output.

Out of scope: any access control inside OpenMetadata or inside an engine that serves data; the access
configuration of the OpenMetadata proof stack and the sending of owners and tags, which the Change that
carries out DR-0050 holds; a record of who viewed which dataset.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None: no accepted requirement states the removed behaviour, so `skip_specs: true` applies, unless its
design finds a requirement to restate.

## Impact

- Published surface: three modules of `di-effect-governance` and three metadata keys of `di-effect-data`
  leave. The changelog of the release that carries this Change lists each.
- Callers inside the repository: two examples and the tests of the removed modules. The study found no
  other caller, and none was found on 2026-11-29; a consumer outside the repository was not searched for.
- What a user loses: a field set by role, and an access decision by tier, classification, region and
  environment, both evaluated in the caller's process and enforced nowhere. DR-0051 states what
  OpenMetadata 2.0.8 offers in their place and what it does not.
- Records: DR-0051 holds the decision and its reasons; the study holds the comparison of six options and
  the runs against OpenMetadata.

Owner: the repository owner. Next action: the tasks of its design, whose facts were read again on
2026-11-29.

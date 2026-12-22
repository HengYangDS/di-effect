---
subject: di-effect:decision:the-kit-describes-data-and-does-not-enforce-access
role: decision
state: canonical
decision_id: DR-0051
decision_status: accepted
date: 2026-11-15
relations:
  current_owner:
    - ../research/role-and-access-model.md
    - ../../packages/di-effect-governance/src/di_effect_governance/policy/redaction.py
  updated_by: DR-0066
---

# DR-0051: The Kit Describes Data and Does Not Enforce Access

## Context

The governance package of the data-platform kit holds four things that concern access. An access
policy evaluates rules on a role, a tier, a classification, a region and an environment: deny rules
first, then allow rules, then a default that denies. A data-map view takes a snapshot and one of
three fixed roles, `viewer`, `owner` and `auditor`, and returns the fields that role may see, with
one access event for each dataset. Redaction helpers mask named keys of a record. An audit builder
returns an event as a mapping and sends it nowhere.

DR-0050 selected OpenMetadata as the data map on 2026-11-15 and reserved the role and access model
for a decision of its own, after a study. The study was written the same day. It read the modules,
the practice of role-based and attribute-based access control, and OpenMetadata's model, and it ran
two runs against a started OpenMetadata 2.0.8.

The study found that the product answers three different questions with one role string: who may see
which entry of the data map, whether the kit's own code may read or write a dataset, and which keys
of the kit's own output are masked. It found that nothing depends on the product's answer. No
package calls the modules; two examples and three test modules do. No accepted requirement names
them. The three roles are a constant that the caller asserts, bound to no user; `owner` is a role
name, and the owner of a dataset plays no part in the decision. On a snapshot that the product
itself writes, the three roles differ in two fields. The governance guide describes masks, policy
versions and an access-request lifecycle that the code does not contain.

The study left one question that evidence cannot settle: whether the kit enforces access at run
time, at its own input and output, or only describes datasets and emits metadata.

## Decision

The repository owner decided that question on 2026-11-15: the kit describes data and emits metadata,
and it does not enforce access. The maintainer put the study's other questions to the owner the same
day with a proposed answer to each, and selected those answers under the owner's delegation, subject
to the owner's veto:

1. The kit is not an enforcement point. The access decision of the governance package leaves the
   product: the rule, the policy, the decision and the two functions that evaluate them. (Replaced
   for the data platform by [DR-0066](dr-0066-policy-list-gateway-and-controlled-writer.md): the
   kit compiles a declarative policy list to native grants and adds a minimal agent read gateway
   and a controlled writer boundary.)
2. OpenMetadata is the authority for who sees the data map. Its roles, policies, teams and ownership
   decide, on its API, its interface and its search. The names `viewer`, `owner` and `auditor` stop
   being access roles, and the role projection of the data-map view leaves with its access events.
   An owner is a relation between a principal and an asset, not a role.
3. A person reads the data map with that person's own identity. The kit's service account writes
   entities and lineage and reads nothing on behalf of a person.
4. Attributes cross to OpenMetadata and rules do not. The kit sends owners, tags, tier and domain
   with the entity it registers. It copies no rule of OpenMetadata and evaluates none.
5. Redaction stays as a utility for the kit's own output: it masks the keys that the caller or the
   pipeline metadata names. It is not an access control, and no document presents it as one.
6. The audit builder stays as a builder of events about what the kit did. It records no decision
   about access, because the kit makes none. (Replaced for the data platform by
   [DR-0066](dr-0066-policy-list-gateway-and-controlled-writer.md): a closed audit record carries
   the allow or deny decision, purpose, policy version, read mode and pin vector.)
7. A user without OpenMetadata gets no visibility model from the kit. The file snapshot of the data
   map stays, without roles.
8. The kit keeps no record of who viewed which dataset. It is not in the read path. (Replaced
   for the data platform by [DR-0066](dr-0066-policy-list-gateway-and-controlled-writer.md): the
   minimal agent read gateway admits allowed reads and the audit record names subject, actor,
   read mode and pin vector.)
9. Region and environment are tags on the asset by convention, and the product's tier names map to
   OpenMetadata's tier tags by a table that the Change carrying this out owns.
10. Pipeline metadata no longer declares an access role, an actor or an environment: a role declared
    in metadata is not an identity.
11. The access-control sections of the governance guide are withdrawn.

## Alternatives Rejected

The study compared six options on the same criteria and states its reason for each; this record
keeps the reasons and not the tables.

- Keeping the product's model and feeding it from OpenMetadata. It makes a second answer to who sees
  an entry, with other roles, over a copy. A copy filled by the kit's service account also bypasses
  the masking that OpenMetadata applies to a person.
- Evaluating OpenMetadata's policies inside the library. Its condition language has no published
  contract: the study counted 16 functions in release 2.0.8 and 22 on the main branch, and the
  documentation of the release names a function that the release rejects.
- Asking OpenMetadata to decide for another principal. The study found no way to do it without an
  administrator's identity.
- Keeping one small decision function, in the standard vocabulary of subject, action, resource and
  context, for the points where the kit itself enforces. This was the study's own recommendation,
  with its strongest objection stated beside it: no input or output path of the kit calls an access
  check and no requirement asks for one, so the function would decide for enforcement points that do
  not exist. The engine that serves the data is where access to data is enforced; a check in a
  library that a caller may skip advises and does not enforce. The owner's decision settles it.
- Embedding a policy engine, or running one beside the kit. It adds a dependency and a policy
  language for the same absent enforcement points.

## Consequences and Boundary

What leaves: the access rule, policy and decision with their evaluation functions; the data-map view
of the governance package, with its three roles, its field prefixes and its access events; the
access parts of the catalog example and of the compliance example; the tests of those modules; the
three metadata keys that declare a role, an actor and an environment; and the access-control
sections of the governance guide. What stays: the redaction helpers, the audit builder, the catalog
and lineage emitters, and the data-map snapshot of the data package. The catalog example stays as
`catalog_governance.py`: it is the only example that calls three builders of the data package.

What the decision costs. A field set for each role, a mask for a metadata value, a gate on the
release version and an audit of reads were promised by the guide or half built in the view;
OpenMetadata 2.0.8 expresses none of them, and the kit no longer tries. A user who runs no
OpenMetadata has no model for who sees the map.

What a deployment must know about OpenMetadata, as the study's runs on release 2.0.8 measured it on
2026-11-15. The maintainer read the organization rule in the release's documentation and did not
repeat the runs. Every user may view everything by default, twice over: the organization policy
carries an unconditional view rule, and the organization's default role grants the same, so removing
the rule alone denies nobody. Search does not apply the policies unless a setting turns that on. A
deny that carries a condition on a tag or an owner refuses the entry and still leaves its row in a
listing. The lineage endpoint returned the reference of a table the caller was denied. Reads are not
logged. A person who does not own a table reads the sample data of a column tagged as sensitive
masked; a service account and the table's owner read it unmasked.

The record rules on what the kit does. It configures no OpenMetadata instance, and it does not rule
on access control inside the engines that serve data. The proof stack's access configuration belongs
to the proof of DR-0050. The decision is carried out by a Change of its own.

## Evidence and Revisit

The evidence owner is the study, [Role and Access Model](../research/role-and-access-model.md). It
holds the sources, the comparison of the six options, the mapping of each product concept to
OpenMetadata, the runs against OpenMetadata 2.0.8, and the questions this record answers.

The kept owner of what stays is
[`policy/redaction.py`](../../packages/di-effect-governance/src/di_effect_governance/policy/redaction.py).
The facts about what leaves were read on 2026-11-15 in `policy/access.py`,
`policy/access_decision.py` and `lineage/data_map.py` of `di-effect-governance`; the Change
`governance-access-model-removal` removed the three modules.

Revisit if an input or output path of the kit is to gain an access check, or a requirement for one
is accepted; if a requirement appears for visibility of single fields of the data map or for an
audit of reads; if OpenMetadata ships a decision endpoint that a service account may call for
another principal, or publishes its evaluator; if a stable release of OpenMetadata changes its
default view rule, its listing behavior, its masking rule or its audit log; or if the owner adopts a
different catalog.

Retire only when a kept owner states that the kit describes data and does not enforce access, who
decides visibility of the data map, what redaction is and is not, and this review trigger, and no
remaining consumer needs this record as its unique rationale.

The repository owner decided on 2026-11-15 that the kit describes and does not enforce. The
maintainer selected the other answers the same day from the study under the owner's delegation,
subject to the owner's veto. The maintainer amended it on 2026-11-29 under the same delegation, when
the Change that carries it out kept the catalog example. The record changed as follows:

| Version | Date       | Class    | Change                                                                   |
| ------- | ---------- | -------- | ------------------------------------------------------------------------ |
| 1.1     | 2026-11-29 | Amended  | Keep the catalog example without its access part; the three modules left |
| 1.0     | 2026-11-15 | Accepted | The kit describes data and does not enforce access                       |

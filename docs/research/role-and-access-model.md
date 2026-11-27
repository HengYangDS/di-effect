---
subject: di-effect:research:role-and-access-model
role: research
state: experimental
relations:
  part_of: README.md
---

# Role and Access Model of the Data-Platform Kit: Practice, OpenMetadata, Ours

- **Last Updated**: 2026-11-27
- **Status**: Promoted 2026-11-15;
  [DR-0051](../decisions/dr-0051-the-kit-describes-data-and-does-not-enforce-access.md) took up
  its recommendations, with the removal that this study names as the alternative to R2, on the
  owner's decision that the kit does not enforce access
- **Research class**: architecture exploration
- **Source corpus**: standards and vendor documentation read on 2026-11-15; the OpenAPI document
  served by an OpenMetadata 2.0.8 server started for this study; two local runs against that
  release, T1 and T2 (section [Experiments][experiments]); the repository at commits
  `3749e56fc` to `b1b86870b` (the product files it describes are identical at both, and decision
  records are quoted as at `b1b86870b`)
- **Normative status**: none; the decision is DR-0051, accepted 2026-11-15. DR-0050
  (accepted 2026-11-15) leaves the role and access model to "a decision of their own, which
  follows a study"; this is that study
- **Confidence**: high on what OpenMetadata 2.0.8 expresses (read from its API and exercised);
  high on the product's model (all modules, tests and examples read); medium on the other
  products (documentation only, some pages old); low on DAMA-DMBOK (primary text not public)

## Question

The data map is OpenMetadata (owner, 2026-11-15). The earlier answer "keep the product's role
model" is withdrawn. Which role and access model should the data-platform kit carry: its own,
OpenMetadata's, or a small model in standard vocabulary with OpenMetadata as one binding? The
study must let that choice be made on evidence: what the standards say, what current products
do, what OpenMetadata can and cannot express, and what the product's code does today.

## Non-Goals

- Deciding. The owner decides, or delegates the decision; a decision record holds it.
- Changing any repository file, lock, extra, test or guide.
- Re-arguing OpenMetadata as the data map or OpenLineage as the lineage standard.
- Designing identity: authentication, single sign-on, token issuance and secret storage.
- Designing enforcement inside a warehouse or lakehouse engine. The study reads their models
  to learn practice; it does not propose that the kit configure them.
- Legal reading of any license or regulation.

## Evidence

The evidence is on two pages, listed in the [index][parts]:

- [Evidence inventory and findings][evidence]: the inventory of 70 rows, S1 to S70, each with
  the address opened, the version or date the source states and how it was read; and the
  findings F1 to F9.
- [Experiments and appendices][experiments]: the experiments E1 to E14 from two local runs
  against OpenMetadata 2.0.8, one line each with the finding it supports; the unverified items
  and the in-repository inventory.

On this page S1 to S3 name the three surfaces of the next section, not sources. This page
cites findings and experiments; the findings name their sources.

## Options and Recommendation

### Three surfaces the product treats as one (analysis)

The modules answer three different questions with one role string. The evidence separates them.

| Surface                                  | Question                                                                          | Today in the product                                                                                                                        | Who can be the authority                                                                                                                |
| ---------------------------------------- | --------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| S1. Visibility of metadata               | Who may see which entry of the data map, and which of its fields                  | `build_data_map_view` over a snapshot. DR-0050 removes the product's own data-map stack                                                     | OpenMetadata: it stores the entries and enforces on its API, its UI and, by a setting, its search ([F5][evidence], F6)                  |
| S2. Access to data by the kit's own code | May this step read or write this dataset, for this principal, in this environment | `evaluate_access` on pipeline metadata, called only by an example. The guide says "Enforce at IO manager and registry"; no such call exists | The engine that serves the data (F2, F3). The kit can enforce only at its own input and output. OpenMetadata governs metadata, not data |
| S3. Redaction of what the kit emits      | Which keys of a record, log line or contract are masked                           | `redact_from_metadata`, `governance.redact_keys`                                                                                            | The kit, for its own output. Classification tags can drive it                                                                           |

```mermaid
flowchart LR
  subgraph OM["OpenMetadata: authority for metadata visibility (S1)"]
    PAP["roles, policies, teams, domains"]
    PDP1["policy evaluator: deny, allow, else deny"]
    ATTR["entities: owners, tags, tier, domain"]
  end
  subgraph KIT["di-effect process"]
    W["write path (bot token): entity requests and OpenLineage events"]
    PEP["enforcement points the kit owns (S2, S3): its input and output, its records and logs"]
    PDP2["small decision function: subject, action, resource, context"]
    AUD["audit event: decision, policy name and version, rule"]
  end
  U["person or agent with its own token"] -->|"read the map: 200, 403 or masked sample data"| PDP1
  PAP --> PDP1
  ATTR --> PDP1
  W --> ATTR
  ATTR -->|"attributes only, never rules"| PDP2
  MEM["in-memory attributes and policy: tests, users without a catalog"] --> PDP2
  PEP --> PDP2
  PDP2 --> AUD
```

Reading the picture: OpenMetadata decides who sees the map and the kit does not repeat that
decision. The kit decides only where it enforces, and takes the facts about a dataset from the
catalog when one is there. Rules never cross the line between the two; attributes do.

### The options on the same criteria

| Criterion                            | O1. Keep the product's model; read entities from OpenMetadata                                                                                                                           | O2. OpenMetadata is the authority; the product asks the server (a) or evaluates exported policies (b); its role words leave                                                   | O3. A small model in standard vocabulary; OpenMetadata is one binding, memory another | O4. Split by surface: O2a for S1, a small evaluator for S2 and S3 with OpenMetadata as attribute source | O5. As O4, with an embedded engine (Cedar, Casbin) or an OPA sidecar as the evaluator | O6. Remove the product's access model; the kit enforces nothing |
| ------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------- | --------------------------------------------------------------- |
| Fidelity to practice                 | Low: roles fixed in code, owner as a role, no action, no policy identity ([F8][evidence])                                                                                               | High for S1. For S2 and S3 its operations (`ViewAll`, ...) describe metadata, not data                                                                                        | High if it stays subject, action, resource, context, effect, deny-overrides           | High on both sides                                                                                      | High; Cedar and OPA bring validation and tests                                        | High: engines and the catalog each decide their own             |
| One authority                        | No. A second answer to "who sees this entry", with other roles, over a copy. A bot-fed copy also bypasses masking: a bot read `PII.Sensitive` sample data unmasked ([E13][experiments]) | Yes for S1. (b) adds a second evaluator of OpenMetadata's language                                                                                                            | Only if the binding reads attributes. If it translates policies, two authorities      | Yes: one per surface                                                                                    | Same as O4                                                                            | Yes                                                             |
| A user without OpenMetadata gets     | Today's behavior                                                                                                                                                                        | Nothing, or OpenMetadata's own stack, several GiB at idle (DR-0050)                                                                                                           | Local decisions and tests                                                             | Local decisions for S2 and S3; no data-map visibility model                                             | Same, with a policy language                                                          | Redaction helpers only                                          |
| A user with OpenMetadata gets        | Two models to reconcile                                                                                                                                                                 | OpenMetadata's whole model                                                                                                                                                    | Attributes from the catalog, decisions in the kit                                     | The catalog's model for the map; its tags and owners feeding the kit's own checks                       | Same                                                                                  | The catalog's model; no kit-side check                          |
| Work to build                        | One read adapter                                                                                                                                                                        | (a) small: pass the caller's token, surface the 403. (b) large: an evaluator for 16 functions, team resolution, operation implication                                         | Medium                                                                                | Medium: reshape about 150 lines, one attribute reader, tests; remove the role projection or rename it   | Medium to large: a dependency, a schema, policy files                                 | Small: deletion                                                 |
| Work to keep true                    | The mapping, the prefixes, the gap to the guide                                                                                                                                         | (a) low. (b) high: 16 functions in 2.0.8, 22 on `main`                                                                                                                        | A mapping of tags, tiers and owners                                                   | The same mapping; nothing that tracks OpenMetadata's rules                                              | The mapping and the engine's releases                                                 | None                                                            |
| Testability against a started server | Only the adapter; agreement of decisions cannot be tested                                                                                                                               | (a) proved in T1 with two principals (E3). (b) needs a conformance suite per release                                                                                          | The binding, with the sequence of E13                                                 | S1 as in E3; the attribute reader by tagging a table and deciding locally                               | Same                                                                                  | S1 as in E3                                                     |
| Migration for today's callers        | None                                                                                                                                                                                    | Two examples and three test modules rewritten or removed. A fourth, `test_audit.py`, tests only the audit builder; it and a third example change only if the audit event does | The same files change                                                                 | The same files change; no package code calls the modules                                                | The same                                                                              | The same files removed                                          |

Facts behind O5: `casbin` 1.43.0 on PyPI dates from 2025-05-10, Apache 2.0, one dependency;
`cedarpy` 4.12.2 dates from 2026-10-14 and states no license or author on PyPI; OPA v1.22.4 is
a separate process.

### Recommendation

| Label                 | Recommendation                                                                                                                                                                                                                                                                                                                                                                                                          | Compared with                          | Cost                                                                                                                              | Why it wins                                                                                                                                                                                                                                                                                                            | Where it does not apply                                                                                                             |
| --------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| Decision Candidate R1 | Take OpenMetadata's model as the authority for visibility of the data map (S1). `viewer`, `owner`, `auditor` stop being access roles. The kit reads the map as the principal it serves and treats the server's 403 as the decision                                                                                                                                                                                      | O1, O3                                 | The prefix projection and its tests go, or survive under another name as export profiles if a file export stays (open question 3) | The catalog stores the entries and already enforces. Its model covers what the product's does and more: roles as records, team inheritance, deny, tags, tiers, ownership, domains ([F5][evidence], F9). A second projection is a second authority, and on the product's own snapshots it distinguishes two fields (F8) | A user with no OpenMetadata keeps the snapshot functions of `di-effect-data` and has no visibility model for them (open question 3) |
| Decision Candidate R2 | Keep one small decision function for the enforcement points the kit owns (S2, S3), in the standard vocabulary: subject (principal, roles, teams), action, resource (owners, tags, domain, attributes), context (environment), effect, deny-overrides, default deny. Give policies a name and a version and carry both, with the rule, into the decision and the audit event. Make redaction an obligation of a decision | O2b, O5, O6                            | A reshaping of `policy/access.py`, a mapping table, new tests. No dependency                                                      | It is already an attribute rule evaluator with the common combining rule (F8). What it lacks is what every source asks for: an action, tags, policy identity (F1, F3). Tier and classification become tags, so the words match OpenMetadata's without copying its rules                                                | If the kit is never to enforce at run time, this is O6 and the module leaves (open question 1)                                      |
| Decision Candidate R3 | OpenMetadata supplies attributes to that function, never rules. Do not evaluate its exported policies in the library; do not ask it to decide for another principal                                                                                                                                                                                                                                                     | O2b, pattern A for third parties       | A reader of owners, tags, tier and domain over REST                                                                               | Its expression language has no published contract and its function set moves (F5). Asking about another principal needs an admin identity (F6)                                                                                                                                                                         | If OpenMetadata publishes an evaluation endpoint for service accounts, or a specification of its evaluator                          |
| Recommendation R4     | Send owners and tags through the entity requests, not through lineage facets                                                                                                                                                                                                                                                                                                                                            | Relying on the `ownership` facet       | None beyond what the draft change already plans for the table request                                                             | In 2.0.8 the facets were accepted and had no effect on an existing table (F7). Policies decide on owners and tags                                                                                                                                                                                                      | A receiver other than OpenMetadata                                                                                                  |
| Recommendation R5     | In the proof stack, state the access configuration instead of inheriting defaults: the defaults grant `ViewAll` to every user twice, by `OrganizationPolicy-ViewAll-Rule` and by the Organization's default role `DataConsumer` ([E14][experiments]), search control is off, and a conditional deny does not filter a listing                                                                                           | Testing against a fresh instance as is | A few setup calls                                                                                                                 | A proof of denial against the defaults proves nothing (F6)                                                                                                                                                                                                                                                             | A proof that only writes                                                                                                            |
| Recommendation R6     | Bring the guide in line with the decision. Its Active sections on RBAC and ABAC, the masking template and the policy lifecycle describe a system the code does not contain                                                                                                                                                                                                                                              | Leaving the guide                      | An edit of about 270 lines of guide                                                                                               | A reader is told that unknown classification is denied and that masks and policy versions exist (F8)                                                                                                                                                                                                                   | —                                                                                                                                   |
| Recommendation R7     | Treat the server's function list as the contract for any convention that uses conditions, and test it: `GET /v1/policies/functions` and `validation/condition`                                                                                                                                                                                                                                                          | Reading the documentation              | One assertion in the service proof                                                                                                | The v2.0.x pages name a function the 2.0.8 server rejects (F5)                                                                                                                                                                                                                                                         | —                                                                                                                                   |

### Reasons, in order of weight

1. Nothing depends on the product's model. No package calls the modules, no accepted
   requirement names them, and DR-0050 removes the product's own data-map stack ([F8][evidence]).
   The cost of change is two examples and three test modules that call it. A fourth test
   module, `test_audit.py`, tests only the audit builder, which a third example also uses.
2. On metadata visibility OpenMetadata's model contains the product's. Every rule the product
   can state on role, tier and classification is a configured rule there; team inheritance,
   ownership, domains, policy versions and introspection come with it (F9).
3. What OpenMetadata cannot express is either outside its surface or a convention. Environment
   and region are tags by convention; per-key field sets, masks by policy, read audit and
   release gating are absent (F5, F6). The first two belong to S2 and S3, where the kit has
   to decide for itself anyway.
4. The kit's evaluator is already the common shape. Deny first, then allow, then deny is
   XACML's deny-overrides, Cedar's rule, Ranger's order and OpenMetadata's (F1, F3, F5). It
   needs vocabulary, not a different engine.
5. A library that mirrors a catalog's rules drifts. Ranger's own page records plugins that
   "will only process allow-conditions" beside a newer server (F4).

### What I looked for against this recommendation, and what I found

| Sought                                                                     | Found                                                                                                                                                                                                                                                                                                                                                       |
| -------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A hole in "OpenMetadata is the authority for visibility"                   | Four, all in 2.0.8: every user holds `ViewAll` by default; search control is off by default; a deny with a tag condition leaves the row in the listing; the lineage endpoint returned the reference of a denied table. And reads are not audited. They are configuration and release facts, not model faults, but a deployment must handle them (R5, risks) |
| A way for the kit to ask OpenMetadata for decisions about other principals | None without admin. Impersonation exists as an operation and in seeded bot roles; not trialed                                                                                                                                                                                                                                                               |
| A stable contract for evaluating its policies elsewhere                    | None found; the function set differs between 2.0.8 and `main`                                                                                                                                                                                                                                                                                               |
| A need for the kit's own decision function                                 | No caller today. The guide states the intent to enforce at run time; no requirement does                                                                                                                                                                                                                                                                    |
| A license or lock conflict                                                 | None: the recommendation adds no dependency and uses REST, as DR-0050 already rules                                                                                                                                                                                                                                                                         |
| An unmaintained component                                                  | None adopted. `casbin` on PyPI has had no release since 2025-05-10, a reason against that form of O5                                                                                                                                                                                                                                                        |

### The strongest argument against it

R2 builds a decision function for enforcement points that do not exist. Today no input or
output path of the kit calls `evaluate_access`, and no requirement asks for it. A kit that is
not an enforcement point does not need a decision point, and keeping one invites a second
vocabulary to maintain. On that argument O6 is right: delete `policy/access.py` and the role
projection, keep redaction as a plain utility, and let OpenMetadata and the engines decide.
The evidence cannot settle this; it turns on whether the owner wants the kit to enforce at run
time (open question 1). If the answer is no, R1, R3, R4, R5, R6 and R7 stand and R2 becomes
"remove".

### What would change my mind

- The owner states that the kit never enforces access: O6 replaces R2.
- Users without a catalog are out of scope for governance: O2a alone, with redaction kept.
- OpenMetadata ships a decision endpoint that a service account may call for another
  principal, or publishes its evaluator as a library or a specification: pattern A or B
  becomes viable and R3 is reopened.
- The conditions the kit must evaluate outgrow attribute matching (time windows, purposes,
  relationships beyond ownership): an engine (O5) earns its dependency; Cedar's model is the
  closest fit to the vocabulary in R2.
- A requirement appears for per-key field sets in the data map that OpenMetadata's operation
  groups cannot give: the projection returns, named as an export profile and fed by entities
  the caller is already allowed to read.

## Risks

| Risk                                                                                                                                                                                   | Impact | Required closure                                                                                                                                                                                                                 |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| The kit reads the map with a bot token and shows the result to a person: the catalog's decision is bypassed, and a bot reads `PII.Sensitive` sample data unmasked ([E13][experiments]) | high   | Decide which principal reads (open question 4); if a bot must read, state that the kit then is an enforcement point and test it                                                                                                  |
| In 2.0.8 a deny with a tag or owner condition does not filter listings, and the lineage endpoint returned a denied table's reference                                                   | medium | Do not rely on listings for confidentiality; turn on search control; re-test on the release that carries the listing gate seen on `main`                                                                                         |
| Every user holds `ViewAll` by default, so a "viewer denied" expectation fails on a fresh instance                                                                                      | medium | R5: the proof stack removes or narrows both default grants on purpose, the rule `OrganizationPolicy-ViewAll-Rule` and the Organization's default role `DataConsumer`, and says so. Removing the rule alone changes nothing (E14) |
| Reads of the data map are not audited by OpenMetadata 2.0.8                                                                                                                            | medium | Decide whether read audit is required (open question 5). If it is, only a kit-side or proxy-side log can give it                                                                                                                 |
| Region and environment are tag conventions, not attributes; a convention can be forgotten on one asset                                                                                 | medium | A check in the kit's write path that every dataset it registers carries the agreed tags; revisit when `matchAnyServiceEnvironment` ships                                                                                         |
| R2 becomes a second authority by stealth if someone restates catalog rules in kit policies                                                                                             | medium | Keep the rule: attributes cross, rules do not; kit policies name actions the kit enforces, never `View*` operations                                                                                                              |
| The mapping of product tiers (`gold`, `silver`) to `Tier.TierN` is a convention with no owner                                                                                          | low    | Name its owner and its table in the decision record                                                                                                                                                                              |
| The guide keeps promising masks, policy versions and lifecycle events                                                                                                                  | medium | R6                                                                                                                                                                                                                               |
| Only one OpenMetadata release was exercised; 2.1.0 is in release candidate                                                                                                             | medium | Repeat the experiments E1 to E14 ([Experiments][experiments]) on 2.1.0 when it is stable                                                                                                                                         |
| The Ranger pages read date from 2015 and 2016, and Unity Catalog and Snowflake were read as documentation only                                                                         | low    | They support practice, not a selection; no closure needed unless one of them is to be adopted                                                                                                                                    |
| The stewardship vocabulary rests on product documentation, not on DAMA-DMBOK                                                                                                           | low    | Read the DMBOK text if the decision record wants to cite it                                                                                                                                                                      |

## Promotion Map

Repository files are in the di-effect worktree unless stated.

| Finding to promote                                                                                                                                        | Target surface                                                                                                                                                                                                                                  | Required proof                                                                                                                                                                           |
| --------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| R1: OpenMetadata is the authority for visibility of the data map; the product's data-map roles leave as access roles                                      | A new decision record under `docs/decisions/` (the one DR-0050 point 8 announces); then an OpenSpec change that removes or renames the projection in `packages/di-effect-governance/src/di_effect_governance/lineage/data_map.py`               | A service test in the OpenMetadata proof with two principals: one reads a table, one receives 403; sample data of a tagged column is masked for the second                               |
| R2: one decision function in standard vocabulary for the kit's own enforcement points, with policy name and version in decision and audit; or its removal | The same decision record; requirements in a `data-platform` or new governance capability under `openspec/specs/`; `policy/access.py`, `policy/access_decision.py`, `policy/audit.py`, `policy/redaction.py`; `tests/unit/di_effect_governance/` | Unit tests for deny-overrides, default deny, unknown tags, obligations; one test that fails on today's code because the decision carries no policy version                               |
| R3: attributes from OpenMetadata, never rules                                                                                                             | Design of that change; a reader beside `catalog/openmetadata.py`                                                                                                                                                                                | A service test: tag a table `Tier.Tier1` over REST, read it back, decide locally                                                                                                         |
| R4: owners and tags travel in entity requests                                                                                                             | The draft change `openspec/changes/data-platform-companion-services` (capability `catalog-lineage`), where it says events carry ownership                                                                                                       | The proof asserts `owners` and `tags` after the table request, and does not assert them after a lineage event                                                                            |
| R5: the proof stack states its access configuration                                                                                                       | `tools/openmetadata` (to be created by that change) and `tests/services/`                                                                                                                                                                       | The stack's setup removes or narrows the default view rule and the Organization's default role `DataConsumer`, and enables search control; the test names all three ([E14][experiments]) |
| R6: the guide matches the decision                                                                                                                        | `docs/guides/data-platform/governance-observability.md`, sections from "Access Control and Visibility - RBAC" to "Access Request and Policy Lifecycle (Minimal)"                                                                                | The documentation checks of the repository                                                                                                                                               |
| R7: the function list is the contract                                                                                                                     | The same service proof                                                                                                                                                                                                                          | An assertion on `GET /v1/policies/functions` for each function a convention uses                                                                                                         |
| The token sequence for a test ([F6][evidence])                                                                                                            | The service proof of the draft change; closes open question 1 of the companion-services dossier                                                                                                                                                 | The sequence of E13, repeated in the `services` session                                                                                                                                  |
| The registry keys `access.role`, `access.actor`, `access.env`                                                                                             | `packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml`                                                                                                                                                                       | Decided with R1: a role declared in pipeline metadata is not an identity                                                                                                                 |

## Open Questions

Only the owner can answer these.

1. Does the kit enforce access at run time, at its own input and output, or does it only
   describe datasets and emit metadata? This decides between R2 and removal (O6).
2. Is a user without OpenMetadata a supported user of the governance package's access
   functions? If not, O2a alone suffices.
3. Does a file export of the data map survive beside OpenMetadata, now that DR-0050 removes
   the data-map stack? If it does, are `viewer`, `owner`, `auditor` kept as names of export
   profiles?
4. Which principal reads the data map when the kit shows it to someone: that person's token,
   or a bot? A bot read `PII.Sensitive` sample data unmasked ([E13][experiments]).
5. Is a record of who viewed which dataset required? OpenMetadata 2.0.8 does not keep one.
6. Are region and environment acceptable as tag conventions in OpenMetadata, and under which
   classification names? Which tier tags stand for `gold`, `silver`, `bronze`?
7. Should the proof stack model least privilege (default view rule and default role removed,
   search control on),
   or OpenMetadata's open default?
8. Do the guide's Active sections on access control state intent to be built, or are they to
   be withdrawn?

## Review Triggers

- OpenMetadata 2.1.0 reaches stable, or any release changes the function list, the listing
  behavior, the masking rule or the audit log.
- OpenMetadata documents or ships a decision endpoint for service accounts, a policy export
  format, or what an approved Data Access Request provisions.
- An input or output path of the kit gains an access check, or a requirement for one is
  accepted.
- A requirement appears for field-level visibility of the data map, for read audit, or for
  purpose or time conditions.
- INCITS 359 or NIST SP 800-162 is revised.
- The owner adopts a different catalog, or a lakehouse or warehouse whose policies the kit is
  to respect.

[evidence]: role-and-access-model/evidence.md
[experiments]: role-and-access-model/experiments.md
[parts]: role-and-access-model/README.md

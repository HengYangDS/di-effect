# Design: Remove The Access Model That The Kit Does Not Enforce

## Context

See `proposal.md` for why. The facts below were read again on 2026-11-29 at `dev` commit `8b687b8b0`.

- `di-effect-governance` holds the access model in three modules: `policy/access.py` (`AccessRule`,
  `AccessPolicy`, `resolve_access_context`, `evaluate_access`), `policy/access_decision.py`
  (`AccessDecision`) and `lineage/data_map.py` (`DATA_MAP_ROLES`, `DataMapViewResult`,
  `build_data_map_view`, `build_data_map_access_event`). No package imports them. Their callers are
  two examples (`governance/catalog_access.py` and `governance/compliance.py`, through their private
  runners) and two test modules (`test_access.py`, `test_data_map_view.py`); the integration test of
  the data-platform examples asserts on the payloads of both examples.
- The policy registry of `di-effect-data`, version 1.0.0 with 171 keys, declares `access.role`,
  `access.actor` and `access.env`. Only the catalog example sets them. Metadata validation reports a key
  that the registry does not declare as a warning, or as an error in strict mode. Every IR audit
  envelope records the registry's version (`policy.registry.version`), and a snapshot test pins it.
  The 0.4.0 release shipped version 1.0.0 with the same keys.
- No accepted requirement names the access model, the data-map view or the three keys. The
  data-platform specification names "catalog governance" among the semantic subjects of the examples.
- The catalog example builds a BI contract, a data API contract, a data-map snapshot with its index and
  a tier filter, catalog entries, a lineage graph, DataHub payloads, an OpenLineage run event and the
  access view. It is the only example that calls `build_bi_contract`, `data_api_contract_from_spec` and
  `filter_data_map_snapshot`. A consumer, as the decisions page of the ruling-and-code study defines
  it, is kept product code, an example or a guide that instructs a reader to use the thing, and a
  module's own tests are not one.
- Texts that name what leaves or count the keys: the governance guide (`governance-observability.md`) and
  the operations page `governance-and-compliance.md`, the metadata table and the key count of the
  data-platform appendix, the key count of the data-platform overview, the governance package README, the
  examples index and the governance examples README, and DR-0051. The docstring of the redaction module
  says it is used "when enforcing governance redaction rules". DR-0051's Consequences say that the
  catalog example leaves, and its evidence links to the three modules and says that those links end when
  this Change removes them. The evidence of DR-0034 counts the 171 keys of its probe of 2026-11-15.

## Goals / Non-Goals

**Goals:**

- No module, metadata key, example or test of the repository models an access decision or a role
  projection, and no text presents the kit as an enforcement point.
- The catalog, contract, snapshot and lineage builders keep the consumers they have now, and the
  redaction module keeps one: the compliance example calls `redact_from_metadata`.

**Non-Goals:**

- A replacement in OpenMetadata or in an engine, the tier-name table and the sending of owners and
  tags (decision 20 gives them to `data-platform-companion-services`).
- Changing the code of redaction or the audit builder. The redaction module's docstring is reworded to
  say that it masks values and is not access control, as DR-0051 (answer 5) asks of every document. Once
  the data-map view leaves, `redact_record`, `redact_records` and `normalize_redact_keys` are called by
  `redact_from_metadata`, their tests and the guide's description only; whether they stay public is not
  decided here.
- Removing the metadata table of the appendix, which unit U12 of `ruling-and-code-repairs` does.

## Decisions

- **Remove the three modules, with no successor and no alias.** 0.5.0 is a breaking release (R5 of the
  decisions page), and a name kept for a caller that does not exist is a part without a consumer. The
  packages `policy` and `lineage` keep their other modules (`audit`, `redaction`, `openlineage`).
  Alternative: deprecate them for one release. Rejected: no caller exists inside the repository, a
  consumer outside it was not searched for, and DR-0051 decides that the kit makes no access decision,
  so a deprecated decision would still mislead for that release.
- **The catalog example stays, without its access part, as `catalog_governance.py`.** The proposal said
  that the catalog-access example leaves. Without it, `build_bi_contract`, `data_api_contract_from_spec`
  and `filter_data_map_snapshot` would have no consumer left, and R5 would remove them now: a decision
  outside this Change. (`build_bi_contract` has one caller in package code, `bi_contract_from_spec`,
  which nothing calls.) The example loses the access policy, the data-map view, its redaction (which
  masks a key that the snapshot builder never writes) and the three metadata keys, and is named after
  what it shows; its payload already names itself `catalog_governance`, a subject that the data-platform
  specification names. Its payload loses the view, its events and the key `data_map_search_count`, which
  repeated `gold_datasets`. Alternatives: remove it and move its other calls into `quality_lineage.py`,
  which saves one example but gives that example a second subject; remove it with nothing moved, which
  leaves the three builders to R5; keep the name `catalog_access`, which names a part that is gone. The
  proposal is amended to say so, with its author and date.
- **The compliance example keeps its redaction, its cost check and their audit events.** It loses the
  policy, the two evaluations and their two `access.check` events. The actor of its audit events is the
  kit's service account (DR-0051, answer 3), `svc-di-effect` in the example, not a role: an audit event
  records what the kit did (answer 6). The constants of the two roles and the environment leave; one
  actor constant takes their place.
- **The three metadata keys leave the registry, and its version becomes 2.0.0.** A role declared in
  metadata is not an identity (DR-0051, answer 10). A pipeline that still declares one gets the warning
  for an undeclared key, or an error in strict mode, so the key set is not compatible with 1.0.0, and
  the version that every IR envelope records says so. The snapshot that pins the version follows.
  Alternative: keep 1.0.0, under which the envelope would name two different key sets.
- **Records follow the code in the same Change.** DR-0051's Consequences say that the access part of the
  catalog example leaves, the example staying as `catalog_governance.py`; its evidence keeps the three
  paths as text and says that this Change removed them; its change table gains a line. The governance
  guide describes the two modules that stay and the examples as they are. The appendix loses the three
  rows and both key counts read 168 with version 2.0.0, so that they mirror the registry until U12
  removes the table. The package README names what the package keeps, its OpenMetadata module and extra
  included. The two counts of 171 in DR-0034 stay: they are the evidence of its probe of 2026-11-15, and
  `decision-record-amendments` amends that record after U12 (decision 19). The study
  `role-and-access-model.md` and the pages of the ruling-and-code study are records of their dates and
  are not rewritten.
- **No requirement changes.** No accepted requirement names what leaves, so `skip_specs` stays.

## Risks / Trade-offs

- [A consumer outside the repository imports a removed module] → It fails at import with the module's
  name; the changelog lists each module and key under Removed with no successor.
- [A pipeline keeps the three keys] → It validates with a warning, or fails in strict mode, which names
  the key; the changelog says to remove them and that the registry's version is 2.0.0.
- [The catalog example keeps builders that a later Change removes] → That Change removes their example
  calls with them; this one does not decide their fate.
- [The coverage carrier's floor] → The removed modules leave with their tests; the kept modules keep
  their own tests (`test_audit.py`, `test_redaction.py`) and examples, which the whole proof measures.

## Migration Plan

A user of `AccessPolicy` or `build_data_map_view` keeps the check in the application or moves it to the
system that serves the data; DR-0051 states what OpenMetadata 2.0.8 offers and what it does not. A user
of the three keys removes them from pipeline metadata. Rollback is a revert of this Change's commit
before 0.5.0 is tagged.

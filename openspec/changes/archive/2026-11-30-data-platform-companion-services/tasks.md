# Tasks

## 0. Before the tasks

- [x] 0.1 Put the four pinned images of design Decision 6 to the owner with their sizes and memory;
      done when the owner's agreement is recorded.
- [x] 0.2 On the pinned 2.1.1 stack, run the token sequence of E13, the create-table request with
      owners, tags, the tier tag and `domains`, and a COMPLETE event to the OpenLineage endpoint;
      done when each answers as the design says, or the design and these tasks are corrected first.

## 1. OpenMetadata over REST

- [x] 1.1 Rewrite `catalog/openmetadata.py` as `openmetadata_client`,
      `build_openmetadata_table_request` and `register_openmetadata_table`, keeping
      `openmetadata_table_fqn`, with the two mapping tables of design Decision 2; done when unit
      tests over an `httpx.MockTransport` see the request's fields, the owner lookup and the refusals
      of a missing column, an unknown type, an unknown tier and an unknown owner.
- [x] 1.2 Give the `openmetadata` extra `httpx` in place of `openmetadata-ingestion`, put it in
      `all`, make the core catalog's record and the governance registry name `httpx`, remove the
      SDK's conflicts, pre-release rule and comments from the root manifest, and collapse the audited
      environments in `noxfile.py`; done when `uv lock --check` and `deptry` pass and the lock holds
      no `openmetadata-ingestion`.
- [x] 1.3 Add the metadata key `catalog.domain` to the policy registry of `di-effect-data`; done when
      the registry's tests pass.

## 2. DataHub leaves

- [x] 2.1 Remove the `datahub` extra, `catalog/datahub.py`, its registry and core catalog records,
      the example `datahub_integration` with its README, index and catalog entries, and their tests;
      done when `git grep -i datahub` finds DataHub only in the changelog, the decision records, the
      release notes, `docs/research/`, `openspec/` and the guide's sentence on DataHub's OpenLineage
      endpoint.
- [x] 2.2 Give the `catalog_governance` example typed `fields`, make it return
      `openmetadata_requests`, and make the integration test assert on them; change the policy
      registry's example of `schema.registry` and the OpenMetadata membrane of
      `target_architecture.py`; done when the examples' and the platform's tests pass.

## 3. OpenLineage

- [x] 3.1 Require a namespace in `openlineage_dataset`, add `openlineage_namespace`, drop
      `dataset_namespace`, make the producer a URI, and build the `jobType`, `schema`, `parent` and
      `columnLineage` facets of design Decision 4; done when unit tests cover each facet, the refusal
      of a dataset without a namespace, and the SDK event that `emit_openlineage_event` builds.
- [x] 3.2 Give the events of the `catalog_governance` and `_fundamental_pit` examples physical
      namespaces; done when their tests pass.

## 4. OpenTelemetry

- [x] 4.1 Fix the plugin's enablement, nesting (each instance's own stack of open spans), slow event
      and empty attributes, and emit the scope-enter event after entry, as design Decision 5 says;
      done when a unit test with the real SDK's in-memory exporter and reader proves the four, with
      two plugins on one hook manager and a scope that fails to enter.

## 5. Proof against the services

- [x] 5.1 Add the OpenMetadata stack, its fixture with the bot token taken before the access
      configuration is narrowed, and the three tests of design Decision 6 in
      `tests/services/openmetadata/`; add the `services` group's two entries; done when
      `nox -s services -- tests/services/openmetadata` passes on the pinned images.
- [x] 5.2 Add the Collector stack, its fixture and the telemetry test, which checks that the spans and
      an OpenLineage event of one run carry one run identifier; done when
      `nox -s services -- tests/services/telemetry` passes.
- [x] 5.3 Remove the Marquez stack, its fixture, its test, `INTEGRATION_MARQUEZ` with its registry
      test and the Marquez lines of the two `tools/` READMEs, and update `SERVICE_TESTS`; done when
      the default `nox -s services` passes.

## 6. Records and the whole

- [x] 6.1 Restate the support-claims requirement of `data-platform` and add the two capabilities;
      update the guides, the governance README, the examples README, index and catalog, and the
      changelog; done when the documentation gates pass.
- [x] 6.2 Run the gates that run alone and the unit, property and integration suites on the lane's
      working tree; done when all pass on the tree that is committed.

## Workflow follow-up

- Record in the study `docs/research/data-platform-companion-services.md` which selections landed.
- The whole proof, the landing and the publication by ETHOS's flow; then the archive of this Change.

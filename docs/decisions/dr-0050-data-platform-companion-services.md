---
subject: di-effect:decision:dr-0050
role: decision
state: canonical
relations:
  current_owner:
    - ../research/data-platform-companion-services.md
    - ../../packages/di-effect-governance/src/di_effect_governance/lineage/openlineage.py
decision_id: DR-0050
decision_status: accepted
owner: repository-owner
date: 2026-11-15
record_reviewed: 2026-11-15
---

# DR-0050: Data Platform Companion Services

## Context

The di-effect data-platform kit sits beside a family of companion services: a catalog and data map,
a lineage receiver, a telemetry backend, orchestrators, BI tools and a transformation tool. The
repository met them through a tree of local stacks, three emitters and the observability plugins,
without a record that said which of them the product stands behind.

Before this decision eleven directories under `tools/` held a Compose stack, and the `services`
session starts two of them: the integration stack that the connector tests use, and the Marquez
lineage stack. It held three emitters: OpenMetadata, DataHub and OpenLineage. Only OpenLineage had
run against a real service, through the Marquez service test; the other two were proved only against
fakes. It also held a data-map module that builds role-scoped views from a snapshot, with its own
access policy, field redaction and audit events, and crawls nothing.

Two findings of 2026-11-15 show what that state cost. The OpenLineage emitter, proved until then
only against doubles, failed the first time it met the real client, and was repaired the same day.
The study that supports this record then compared the OpenMetadata table payload with the
create-table request that the server documents, and the two do not match; no test could see that,
because the fake client accepts any method the emitter finds. The study did not run that payload
against a server. The data map, the lineage events and the telemetry are three different contracts
with three different receivers, and the repository had never written down which ones it keeps.

## Decision

The repository owner fixed three points on 2026-11-15: the data map is OpenMetadata, the lineage
standard is OpenLineage, and the observability selection must consider OpenTelemetry. The owner
delegated the remaining selections; under that delegation the maintainer selected them from the
dossier the same day:

1. Data map: OpenMetadata, run as server, database and search engine, without its ingestion
   container.
2. The product talks to OpenMetadata over its REST interface with the HTTP client the product
   already uses. The `openmetadata-ingestion` distribution leaves the product's extras.
3. Lineage: OpenLineage events with real datasource namespaces and the facets the dossier lists.
   The receiver of record for the proof is OpenMetadata's OpenLineage endpoint. Marquez stays only
   until that proof passes, and then its stack leaves.
4. DataHub: the emitter, its extra, its example and its stack leave. A DataHub user is served by
   the same OpenLineage events at DataHub's own OpenLineage endpoint.
5. Observability: the OpenTelemetry API and SDK stay the product's telemetry surface. Exporters
   stay the application's to configure, as DR-0015 rules. The proof is an OpenTelemetry Collector
   that writes what it received to a file. The Prometheus and Grafana stack leaves; the product's
   Prometheus plugin stays.
6. Orchestrators: the adapters for Airflow, Dagster, Prefect and DolphinScheduler stay, and each
   gets a stack only together with a proof that runs one exported pipeline.
7. BI (Metabase, Superset) and dbt: no product code talks to them, so their stacks leave. A user
   reaches them through OpenMetadata's own connectors.
8. The role and access model is not decided here. The data-map module and the policy modules of
   the product stay unchanged until a decision of their own, which follows a study that compares
   the product's model with OpenMetadata's and with current practice.
9. The rule behind all of it: a service stack stays only with a session that starts it and a test
   that talks to it.

## Alternatives Rejected

The dossier compared every option below and states its reason; this record keeps the reasons and
not the tables.

- DataHub or Amundsen as the data map. The owner fixed OpenMetadata, and the server alone serves
  the API, the UI and the lineage, so a second catalog duplicates the store the decision keeps.
- The official Python SDK kept in an extra, or its release candidate. The distribution pins `boto3`
  below the floor that `di-effect-adapters` declares, so it cannot resolve beside the product, and
  the release candidate that relaxes the cap is not a stable release. No lighter official client
  exists.
- Marquez alone, or both receivers, as the lineage proof. One receiver suffices and OpenMetadata
  is the one the proof already starts for the data map. Marquez adds a second service with no
  assertion the other does not give; its last tagged version dates from March 2025, and it
  publishes no arm64 image.
- Keeping the DataHub emitter out of the aggregate extra. DataHub accepts the same OpenLineage
  events at its own endpoint and builds lineage from them, column lineage included, so the emitter
  adds only the aspects that OpenLineage does not carry. The extra still drags a pre-release pin
  from 2017 through its dependencies.
- The debug exporter, Jaeger, the all-in-one Grafana image, or Prometheus with Grafana, as the
  telemetry proof. The debug exporter's assertion reads a service log; Jaeger asserts traces only;
  the all-in-one image bundles five services behind one tag, so its acceptance is opaque; and the
  Prometheus and Grafana pair needs admin credentials and a volume without proving more than
  receipt. The Collector's file exporter gives a deterministic assertion from one image.
- Keeping every stack as documentation. A stack that no session starts and no test talks to is
  configuration that cannot be false and cannot be proved, and the dossier found several pinned
  behind their current releases.

## Consequences and Boundary

What leaves: the DataHub emitter, its extra, its example and its stack; the OpenMetadata ingestion
distribution from the extras; the Prometheus and Grafana stack; the Marquez stack once the
OpenMetadata proof passes; the BI and dbt stacks; the data-map stack, whose service runs a command
of the removed repository tooling; and each orchestrator stack until it returns with its proof.
What arrives: an OpenMetadata stack without the ingestion container, a Collector stack for the
telemetry proof, and a lineage proof against OpenMetadata's OpenLineage endpoint.

The dossier measured the costs on 2026-11-15. The OpenMetadata stack takes minutes to answer its
version endpoint after start and several GiB of memory at idle across server, database and search
engine. The server and database images are about 650 MB compressed; the ingestion image, which the
stack leaves out, is about 2 GB. The Collector is one light container. Dropping the DataHub emitter
loses first-party aspects that OpenLineage does not carry, and talking over REST loses the
client-side validation an SDK would give.

The dossier found defects in today's code on 2026-11-15, and the decision has to repair them. They
differ in how they were established:

- Read from the documented request, not run against a server: the OpenMetadata payload does not
  match the create-table request. It has no columns, which the request requires; it names one
  owner where the request takes a list of owner references; its tags are plain strings where the
  request takes tag labels; and it names the schema by its bare name where the request takes the
  schema's qualified name.
- Proved with a probe against the real SDK: the OpenTelemetry plugin stays disabled until the
  application imports the trace module, its spans never nest, and its event for a slow dependency
  is added to an ended span and lost.
- Read from the code: the OpenLineage builder defaults the dataset namespace to a placeholder,
  which Marquez accepts and OpenMetadata cannot map to a service.

The record does not decide the bot-token path of the OpenMetadata proof, the role and access model,
or whether the product gains an exporter of its own beside the application's. The read adapter
from OpenMetadata to the data-map module depends on the later role-model decision, and this
record does not promise it. The selection is carried out by a Change of its own, not by the
governance Change.

## Evidence and Revisit

The evidence owner is the dossier,
[Data Platform Companion Services](../research/data-platform-companion-services.md). It
holds the sources, the findings, the three defects, and the alternatives tables this record
summarizes.

The kept owners of today's facts are the three emitters,
[`catalog/openmetadata.py`](../../packages/di-effect-governance/src/di_effect_governance/catalog/openmetadata.py),
[`catalog/datahub.py`](../../packages/di-effect-governance/src/di_effect_governance/catalog/datahub.py)
and [`lineage/openlineage.py`](../../packages/di-effect-governance/src/di_effect_governance/lineage/openlineage.py);
the plugin,
[`plugins/opentelemetry.py`](../../packages/di-effect-observability/src/di_effect_observability/plugins/opentelemetry.py);
the two proved stacks, [`tools/integration`](../../tools/integration/README.md) and
[`tools/lineage`](../../tools/lineage/README.md); and the `services` session in
[`noxfile.py`](../../noxfile.py).

Revisit if OpenMetadata 2.1.0 reaches stable or its ingestion licence or `boto3` cap changes; if
OpenLineage ships a trace-context facet or Python logs reach Stable; if the semantic conventions or
the OTLP common packages publish a non-beta version; if Marquez publishes a release or an arm64
image, or is archived; if DataHub's OpenLineage endpoint gains or loses fidelity; if the owner
adopts a different proof host or refuses the stack's memory cost; or if any of the fixed products
changes its licence or its OpenLineage receiver.

Retire only when a kept owner states the selections and their reasons, the stacks and extras that
left, the role-model boundary, and this review trigger, and no remaining consumer needs this record
as its unique rationale.

The repository owner fixed the data map, the lineage standard and the OpenTelemetry consideration on
2026-11-15 and delegated the other selections. The maintainer selected them the same day under that
delegation, subject to the owner's veto; the role and access model was reserved for a later
decision, which is [DR-0051](dr-0051-the-kit-describes-data-and-does-not-enforce-access.md). The
record changed as follows:

| Version | Date       | Class    | Change                                      |
| ------- | ---------- | -------- | ------------------------------------------- |
| 1.0     | 2026-11-15 | Accepted | Select the data-platform companion services |

# catalog-lineage Specification

## Purpose

Catalog tables and lineage events of the `di-effect-governance` package: the create-table request
that registers a catalog entry in OpenMetadata, and the OpenLineage run events that name each
dataset's physical namespace and carry its facets.

## Requirements

### Requirement: Tables Reach OpenMetadata As The Server's Create Request

The governance package MUST register a catalog entry in OpenMetadata over its REST interface with
the create-table request that the server documents: the table name, the schema's qualified name,
typed columns, owners as entity references and tags as tag labels. It MUST NOT depend on
`openmetadata-ingestion`.

#### Scenario: a table round trip

- GIVEN a catalog entry with two columns, one owner, one tag and the tier `gold`
- WHEN the package registers it on a running OpenMetadata server with a bot token
- THEN a read of the table by its qualified name MUST return the two columns, the owner, the tag and
  the tier tag that the mapping table gives `gold`
- Acceptance:
  tests/services/openmetadata/test_openmetadata.py::test_a_table_reads_back_with_its_columns_owner_tags_tier_and_domain

#### Scenario: an entry the server cannot take is refused before the request

- GIVEN a catalog entry without columns, or with a tier that the mapping table does not name
- WHEN the package builds the request
- THEN it MUST raise an error that names the missing columns or the unknown tier, and send nothing
- Acceptance:
  tests/unit/di_effect_governance/test_openmetadata.py::test_an_entry_the_server_cannot_take_is_refused,
  tests/unit/di_effect_governance/test_openmetadata.py::test_a_refused_entry_sends_nothing

#### Scenario: the package carries no ingestion dependency

- GIVEN the governance package's manifest and its modules
- WHEN its dependencies, its extras and its imports are read
- THEN neither a dependency nor an import of `openmetadata-ingestion` MUST appear
- Acceptance:
  tests/unit/di_effect_governance/test_package_extras.py::test_the_package_declares_no_openmetadata_ingestion

### Requirement: Tier And Domain Cross With The Table

The tier and the domain of a catalog entry MUST travel with its create-table request, the tier as an
OpenMetadata tier tag through the mapping table that the package owns. The package MUST NOT evaluate
or copy an access rule of OpenMetadata.

#### Scenario: a tier maps to its tag

- GIVEN a catalog entry whose tier is `silver` and whose domain is `Finance`
- WHEN the package builds its request
- THEN the request MUST carry the tier tag that the mapping table gives `silver` and the domain
  `Finance`
- Acceptance:
  tests/unit/di_effect_governance/test_openmetadata.py::test_a_tier_maps_to_its_tier_tag,
  tests/unit/di_effect_governance/test_openmetadata.py::test_the_request_is_the_create_table_request_of_the_server

### Requirement: Lineage Events Name Physical Namespaces And Share The Run Identifier

An OpenLineage run event that the package builds MUST name each dataset in the namespace of its
physical store and each job in a namespace of the product, and MUST NOT fall back to a placeholder
namespace. The event MUST carry the job type, the schema of a dataset whose columns are known, the
parent run when the run belongs to a pipeline run, and the column lineage of an output whose column
mapping is known. Its run identifier MUST be the one that the spans of the same run carry as
`di.run_id`.

#### Scenario: a lineage event becomes an edge in OpenMetadata

- GIVEN two tables registered on a running OpenMetadata server and a COMPLETE run event from one to
  the other, with a column lineage facet
- WHEN the event is posted to the server's OpenLineage endpoint
- THEN a read of the lineage of the output table MUST return an edge from the input table
- Acceptance:
  tests/services/openmetadata/test_openmetadata.py::test_a_complete_event_with_column_lineage_becomes_an_edge

#### Scenario: no namespace, no event

- GIVEN a dataset without a namespace
- WHEN the package builds a run event for it
- THEN it MUST raise an error that names the dataset
- Acceptance:
  tests/unit/di_effect_governance/test_openlineage.py::test_the_run_event_refuses_a_dataset_without_a_namespace

#### Scenario: the event carries the run identifier its spans carry

- GIVEN a run whose spans carry `di.run_id`
- WHEN the package builds the run's event from the identifier of the run's event context
- THEN the event's `run.runId` MUST equal the `di.run_id` of the run's spans
- Acceptance:
  tests/integration/di_effect_governance/test_run_identifier.py::test_the_event_of_a_run_carries_the_run_id_its_spans_carry

### Requirement: Lineage Events Carry A Time That OpenMetadata Accepts

The event time of an OpenLineage run event that the package builds MUST be UTC with the `Z`
designator, which the OpenLineage endpoint of OpenMetadata requires.

#### Scenario: the default event time

- GIVEN a run event built without an event time
- WHEN its event time is read
- THEN it MUST end in `Z` and MUST NOT carry the offset `+00:00`
- Acceptance:
  tests/unit/di_effect_governance/test_openlineage.py::test_the_event_time_uses_the_z_designator

### Requirement: OpenMetadata carries attributes and not rules

The OpenMetadata table request MUST carry attributes (owners, tags, tier and domain) and MUST
refuse policy rule metadata such as `rules`, `policy`, `conditions` or `obligations`.

#### Scenario: Attributes cross and rules are refused

- GIVEN a catalog entry with owners, tags, tier and domain, and entries carrying rule metadata
- WHEN the table request is built
- THEN attributes MUST cross and a rule key MUST be refused
- Acceptance:
  tests/unit/di_effect_governance/test_openmetadata_projection.py::test_attributes_cross_to_openmetadata_but_rules_do_not

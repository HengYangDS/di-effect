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

#### Scenario: an entry the server cannot take is refused before the request

- GIVEN a catalog entry without columns, or with a tier that the mapping table does not name
- WHEN the package builds the request
- THEN it MUST raise an error that names the missing columns or the unknown tier, and send nothing

### Requirement: Tier And Domain Cross With The Table

The tier and the domain of a catalog entry MUST travel with its create-table request, the tier as
an OpenMetadata tier tag through the mapping table that the package owns. The package MUST NOT
evaluate or copy an access rule of OpenMetadata.

#### Scenario: a tier maps to its tag

- GIVEN a catalog entry whose tier is `silver` and whose domain is `Finance`
- WHEN the package builds its request
- THEN the request MUST carry the tier tag that the mapping table gives `silver` and the domain
  `Finance`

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

#### Scenario: no namespace, no event

- GIVEN a dataset without a namespace
- WHEN the package builds a run event for it
- THEN it MUST raise an error that names the dataset

### Requirement: Lineage Events Carry A Time That OpenMetadata Accepts

The event time of an OpenLineage run event that the package builds MUST be UTC with the `Z`
designator, which the OpenLineage endpoint of OpenMetadata requires.

#### Scenario: the default event time

- GIVEN a run event built without an event time
- WHEN its event time is read
- THEN it MUST end in `Z` and MUST NOT carry the offset `+00:00`

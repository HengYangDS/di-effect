# Proposal: Prove The Companion Services The Product Stands Behind

## Why

DR-0050 selected on 2026-11-15 which companion services the data-platform kit stands behind: OpenMetadata
as the data map, OpenLineage as the lineage standard, and OpenTelemetry as the telemetry surface. The code
does not yet meet that selection. Of the three, only OpenLineage has met a real service in a test: one
event sent to Marquez and read back.

The dossier behind the record found what that costs. The OpenMetadata table payload does not match the
create-table request the server documents; no test can see it, because the emitter is tested against a fake
client. The OpenTelemetry plugin stays disabled until the application imports the trace module, never nests
its spans, and loses its slow-dependency event; its tests use doubles. The lineage builder names datasets
in a placeholder namespace that OpenMetadata cannot map to a service. The `openmetadata-ingestion`
distribution caps `boto3` below the floor that `di-effect-adapters` declares, and the DataHub extra carries
a pre-release pin from 2017 through its dependencies. Found on 2026-11-15: a full upgrade of the lock
would move other packages back to older versions, because that distribution's caps then bind the whole
resolution.

The owner admitted it on 2026-11-28. Its work begins after `dolphindb-adapter-repairs`, in the order that
the maintainer proposed and the owner admitted on 2026-11-28 (decision 21 of
`docs/research/ruling-and-code-differences/decisions-14-to-22.md`), and it then gains its requirements,
design and tasks.

## What Changes

- **BREAKING** The `datahub` extra of `di-effect-governance`, the DataHub emitter and its example are
  removed. A DataHub user sends the product's OpenLineage events to DataHub's own OpenLineage endpoint.
- **BREAKING** The `openmetadata` extra no longer installs `openmetadata-ingestion`. The product talks to
  OpenMetadata over its REST interface with the HTTP client it already uses, and builds the request the
  server documents: columns, owner references, tag labels and the qualified schema name.
- **BREAKING** OpenLineage events name datasets in the namespace of their physical store and jobs in a
  namespace of the product, never in the placeholder; they carry the job type, the dataset schema, the
  parent run and the column lineage where a mapping is known. A lineage event and the spans of the same
  run share one run identifier.
- Owners and tags reach OpenMetadata with the entity the kit registers, not through lineage facets: in a
  run against release 2.0.8 the ownership and tags facets of an event were accepted and changed nothing
  on an existing table. DR-0051 rules that such attributes cross to OpenMetadata and that rules do not.
- The tier and the domain of an entity cross with it as well, and a table maps the kit's tier names to
  the tier tags of OpenMetadata, as DR-0051 rules; the emitter names neither today. This is row
  DR-0051:59 of the study `docs/research/ruling-and-code-differences.md`, which no draft held and which
  was given to this one on 2026-11-17, because its scope holds the emitter.
- The OpenTelemetry plugin enables itself without an import by the application, nests the spans of one
  resolution, records the slow-dependency event before the span ends, and omits attributes that have no
  value. Exporters stay the application's to configure, as DR-0015 rules.
- The `services` session proves each selection against the real service: an OpenMetadata stack of server,
  database and search engine, without the ingestion container, with a table created and read back and a
  lineage event read back as an edge; and an OpenTelemetry Collector that writes what it received to a
  file, with the product's spans and metrics read from that file.
- The OpenMetadata proof stack states its access configuration instead of inheriting the defaults. A
  fresh instance lets every user view everything twice over, by a rule of the organization policy and by
  the organization's default role, so a proof that a person is refused means nothing until both are
  narrowed.
- The Marquez stack and its test leave once the OpenMetadata lineage proof passes.

Out of scope: the role and access model of the data map, which gets a decision of its own after its study;
a stack and a proof for any orchestrator adapter, each of which arrives with a test that runs one exported
pipeline; an exporter owned by the product; a bridge between OpenMetadata and traces; crawlers and the
OpenMetadata ingestion container.

## Capabilities

### New Capabilities

None until its design, so `skip_specs: true` applies. Intended:

- `catalog-lineage`: what the product sends to a data map and to a lineage receiver, in which shape, and
  what a receiver must be able to read back.
- `telemetry`: which spans, metrics and attributes the observability plugins emit, and when the plugin is
  active.

### Modified Capabilities

None until its design. Intended:

- `data-platform`: the support-claims requirement gives OpenMetadata as its example of a target design
  that is not current support. Its scenario is restated once tracked code and a passing test make
  OpenMetadata current.

## Impact

- Published surface: one extra removed and one changed in `di-effect-governance`; the namespaces of lineage
  events change, so a receiver that mapped the placeholder namespace must be reconfigured. The changelog of
  the release that carries this Change lists each.
- Proof: the `services` session gains two stacks. The OpenMetadata stack needs several GiB of memory
  and minutes to start; a runner must provide that, or the OpenMetadata proof runs on a declared host
  only.
- The token path of the proof: the study of the role and access model ran, on an untouched instance of
  release 2.0.8 and in one scripted pass, the sequence that obtains an administrator token, creates a
  service account and a person and obtains their tokens, without a person at a screen and without a
  write to the database. The design repeats it in the `services` session before tasks are written. The
  table round trip and the lineage edge with a token are still to be run.
- Records: DR-0050 and the study `docs/research/data-platform-companion-services.md` hold the comparison
  of alternatives, the measurements and the review triggers; DR-0051 and the study
  `docs/research/role-and-access-model.md` hold the access decision and the runs against OpenMetadata;
  DR-0015 keeps the exporter rule.

Owner: the repository owner. Next action: when its work begins, the design comes first, with the token
path of the OpenMetadata proof. Read again: when its work begins.

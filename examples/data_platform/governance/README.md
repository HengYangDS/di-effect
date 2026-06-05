# Governance Examples

`governance/` owns data-platform examples for quality, lineage, catalog access, compliance, and
external governance runtime profiles.

The current LTS governance boundary is local observe/advise/apply planning with explicit filesystem
state, advice, proof, evidence, Chronicle, and projection refs. Catalog and lineage examples emit
metadata-shaped payloads; they do not make DataHub, OpenMetadata, OpenLineage, or any external
portal the semantic owner of current support.

The Python public modules are payload runners: `main()` returns `dict[str, object]`.
`external_runtime_profile/` is a profile fixture, not a Python runner.

## Public Examples

| File                                                     | Current role                                                             |
| -------------------------------------------------------- | ------------------------------------------------------------------------ |
| [`quality_lineage.py`](quality_lineage.py)               | Repo-owned quality checks and lineage records.                           |
| [`datahub_integration.py`](datahub_integration.py)       | Catalog metadata emission payload, not portal execution.                 |
| [`catalog_access.py`](catalog_access.py)                 | Governance pipeline with IR emission and local metadata refs.            |
| [`compliance.py`](compliance.py)                         | Compliance and cost guardrail payloads.                                  |
| [`external_runtime_profile/`](external_runtime_profile/) | External project profile fixture for observe/advise filesystem evidence. |

Private `_...` directories hold implementation support for the public examples.

---

## Run

```bash
di-effect repo workflow examples --example examples.data_platform.governance.quality_lineage
di-effect repo workflow examples --example examples.data_platform.governance.datahub_integration
di-effect repo workflow examples --example examples.data_platform.governance.catalog_access
di-effect repo workflow examples --example examples.data_platform.governance.compliance
```

Run the external runtime profile when validating current LTS governance over a non-repo project
shape:

```bash
di-effect repo governance external-run \
  --profile examples/data_platform/governance/external_runtime_profile/governance-profile.json \
  --filesystem-runtime \
  --output summary
```

---

## Related Subjects

- [`../observability/`](../observability/): monitoring and health examples.
- [`../quant/`](../quant/): workflows that publish governance metadata.

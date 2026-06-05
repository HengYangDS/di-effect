# Design: harness-external-mechanism-coverage

---

## Intent

External analogues are evidence for harness shape, not authority. The status report should therefore
compress their row-level mechanism facets into a derived coverage view without creating a second map
or requiring new authored fields.

---

## Projection Shape

The report derives `external_mechanism_coverage` from `external_reference_models`:

- `facet`: the bounded mechanism facet id.
- `external_reference_ids`: sorted ids of external rows declaring that facet.
- `repo_projection_refs`: sorted union of repo projection refs carried by those rows.

The report summary derives `external_mechanism_facet_count` from the number of coverage rows.
Because the JSON payload gains a top-level projection and summary field, the report schema version
advances from `1` to `2`.

---

## Boundaries

- The projection is read-only.
- The source remains `docs/_meta/agent_harness_surface_map.json`.
- External URLs remain evidence labels; no network fetch or authority import occurs.
- The harness map schema does not gain a new authored field for this slice.

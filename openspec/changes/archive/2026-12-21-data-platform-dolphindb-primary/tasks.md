# Tasks

## 1. Target contract for the DolphinDB-primary lakehouse target

- [x] 1.1 Replace `primary_ingest` and `ingest_engine_policy` in `target_architecture.py` with the
      declared open lakehouse and fallback, warehouse engine roles, tiered-storage options, stream
      ingress, CDC ingress by source and one-way lake exchange under schema
      `di-effect.quant-target-architecture.v2`. Done when `to_dict()` carries those fields and
      validation accepts the default target.
- [x] 1.2 Replace the SeaTunnel role membrane with the Orca and DuckLake membranes and restate the
      DolphinDB membrane's fallback and warm alternate from DR-0060. Done when the target has five
      membranes and every membrane states its full record.
- [x] 1.3 Validate the new declarations and report each changed value with its rule. Done when a
      target changed in one of the new fields returns the issue for that field.
- [x] 1.4 Update `test_target_architecture.py` and `test_target_topology_boundary.py` to the new
      contract, the new membrane set and one failing-mutation check per new validation rule. Done
      when both files pass.

## 2. Specification delta

- [x] 2.1 Finish the `data-platform` delta: the removal, the two modified requirements and the five
      added requirements each name existing tests; the Support Claims scenario names the target
      centres of DR-0060. Done when `openspec validate data-platform-dolphindb-primary --strict`
      passes and `tests/unit/repository/test_spec_acceptance.py` passes.

## 3. Documentation claims

- [x] 3.1 Update the quant-platform blueprint and the DolphinDB evaluation note to the target the
      contract declares. Done when the blueprint names each target role from the contract and
      `test_data_platform_claims.py` passes.

## 4. Verification

- [x] 4.1 Run the platform, repository and lakehouse unit tests, the lint and import sessions, and
      the repository format check. Done when every session passes.
- [x] 4.2 Have the whole change reviewed independently. Done when each finding is answered in code
      or in the design.

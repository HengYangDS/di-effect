# Design: Pipeline Spec Feature Store Registry Fix

---

## Context

The feature-store example moved support packages from public-looking names such as `workflow` to
private underscore package names. The public feature-store entrypoint remained stable, but the
pipeline spec builder registry references the implementation builder directly and therefore must
follow the canonical private support module path.

## Decision

Update only the registry entry for `stage5_feature_store_spec` to point at
`examples.data_platform.feature_store._workflow.pipeline`. This preserves the existing builder
callable, avoids a compatibility alias, and keeps the policy test as the enforcement surface.

## Alternatives Rejected

- Add `examples.data_platform.feature_store.workflow` as a forwarding package: rejected because
  repository rules prohibit compatibility alias shells for removed paths.
- Remove the feature-store builder from the registry: rejected because the feature-store pipeline
  remains a governed spec builder.
- Change the test to ignore this builder: rejected because protected branch publication must catch
  stale registry paths.

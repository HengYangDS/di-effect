# proof-lane-execution Spec Delta

## REMOVED Requirements

### Requirement: Pre-3.12 Proof Lane Compatibility Scenarios

- Reason: The Python 3.12 epoch switch removes active py36 compatibility analysis and legacy
  interpreter-lane host-tool constraints from proof-lane execution.
- Migration: Use Python 3.12 epoch analysis and retired-interpreter lane wording in the live
  proof-lane execution spec. The removed scenario titles were
  `full mode reuses single-pass py36 compatibility analysis without narrowing scope` and
  `legacy Python lane skips incompatible host-only dev tools`.

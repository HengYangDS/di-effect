# Proposal: Synchronize Archive Naming Terminology

## Background
The repository had inconsistent naming for historical documents, using both 'archive' and 'archives'.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: change=standardized archive naming (singular) across all governance and check policies; subject=governance-naming; reuse=extend; facet:surface=cli; facet:lifecycle=validation; facet:execution=host

## Scope
- Rename all 'archives' directories to 'archive'.
- Update all code logic and policy attributes to use 'archive' (singular).
- Synchronize all unit tests to match the new naming convention.

## Success Criteria
- No 'archives' (plural) directories remain in the repository.
- All unit tests pass with the new 'archive' naming.
- Policy gates pass.

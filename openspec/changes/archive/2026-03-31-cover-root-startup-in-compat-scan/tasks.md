# Tasks: Cover Root Startup In Compat Scan

______________________________________________________________________

## Status

- State: archived
- Progress: 5/5 completed
- Last Updated: 2026-03-31

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the default compat-import proof surface leaves tracked root startup helpers such
  as `repo_startup.py` or `repo_path_bootstrap.py` uncovered when the extra-path policy omits
  them.

______________________________________________________________________

## Implementation

- [x] 1.1 Add tracked root startup helpers such as `repo_startup.py` and
  `repo_path_bootstrap.py` to the compat-import extra-path policy.
- [x] 1.2 Keep the targeted compat-import policy proof aligned with the expanded default surface.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted pytest coverage for compat-import policy defaults and the default-scan proof.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after merge and live spec synchronization.

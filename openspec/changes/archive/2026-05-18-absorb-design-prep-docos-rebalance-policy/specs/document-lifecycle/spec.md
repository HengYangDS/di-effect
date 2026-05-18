## ADDED Requirements

### Requirement: DocOS Rebalance Applies Directory-Shape Policy

DocOS rebalance MUST apply tracked directory-shape thresholds to authored documentation while
excluding generated documentation from directory profile calculations.

#### Scenario: directory-shape findings are produced from tracked policy

- GIVEN the DocOS rebalance policy declares maximum directory depth, direct file count, and direct
  subdirectory count thresholds
- WHEN `di-effect docs rebalance` scans authored documentation
- THEN the report MUST include findings when directories exceed those thresholds
- AND the report summary MUST count those directory-shape findings separately from file-level
  merge, split, and depth findings

#### Scenario: generated docs are excluded before profile construction

- GIVEN the DocOS rebalance policy excludes generated documentation paths
- WHEN directory profiles are built
- THEN excluded generated paths MUST NOT contribute to file, depth, or child-directory counts

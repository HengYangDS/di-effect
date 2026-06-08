## ADDED Requirements

### Requirement: Examples Catalog Projections Stay Auto-Block Governed

Examples catalog projection blocks MUST be governed by `di-effect docs auto-blocks` and rendered
from the canonical examples catalog projection helpers.

#### Scenario: examples catalog projections refresh from catalog renderers

- GIVEN `examples/index.md` contains the `examples_public_catalog` generated block
- AND `examples/README.md` contains the `examples_proof_matrix` generated block
- WHEN `di-effect docs auto-blocks` runs
- THEN both blocks MUST be rendered from `EXAMPLE_CATALOG` through
  `di_effect_tooling.workflow.execution.example_docs`
- AND `di-effect docs auto-blocks --check` MUST report drift when either block diverges from that
  rendered output

#### Scenario: existing examples auto-block markers remain stable

- GIVEN an examples document uses `<!-- DOC-AUTO: <id>:start -->` as its generated block start
  marker
- WHEN `di-effect docs auto-blocks` refreshes that block
- THEN the refresh MUST preserve the existing marker spelling
- AND other auto-block documents MAY continue using `<!-- DOC-AUTO: <id> -->`

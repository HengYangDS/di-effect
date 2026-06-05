## ADDED Requirements

### Requirement: Root Guidance Contracts Use Current Registry Semantics

Repository root guidance documents MUST satisfy their declared document contracts, and registry
completeness checks MUST inspect the current registry entry key without reviving retired key shapes.

#### Scenario: examples README satisfies declared heading contract

- GIVEN `docs/_meta/contracts.toml` declares the `examples-root-readme-structure` contract
- WHEN the root guidance document contract test evaluates `examples/README.md`
- THEN `examples/README.md` MUST expose the required `Directory Contract`, `Run`, `Subject Map`,
  `Core`, `Pipeline DSL`, `Data Platform`, and `More Navigation` headings in declared order
- AND the document MUST continue to explain authored example boundaries without becoming a generated
  artifact index

#### Scenario: registry completeness ignores retired entries key

- GIVEN registry completeness checks read current DocOS registry entries from the `documents` key
- AND a payload contains only the retired `entries` key
- WHEN `check_registry_completeness` evaluates that payload
- THEN the checker MUST NOT treat `entries` as the current registry authority
- AND missing-field diagnostics MUST apply to malformed current `documents` entries

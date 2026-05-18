# Delta for repo-ontology-governance

---

## MODIFIED Requirements

### Requirement: Assembly-Internal Dependency Policies Bind To Typed Module Identities

The repository MUST bind assembly-internal dependency contract rows to RepoOS `Module` IDs plus
owning `Assembly` IDs so intra-assembly structure stays typed when paths or package shapes change.

#### Scenario: Module contract row stays RepoOS-aligned

- GIVEN a canonical module dependency contract row
- WHEN repository policy loads that row
- THEN the row MUST declare a `mod:` source scope ID and `pkg:` owning assembly ID
- AND every allowed dependency target MUST resolve to another `mod:` ID inside that same assembly

#### Scenario: Module identity survives internal reorganization

- GIVEN maintainers move files between governed directories inside one assembly
- WHEN they keep the same module-scope identity and update owned paths
- THEN the repository MUST treat that as internal storage relocation instead of semantic replacement
- AND downstream proofs MUST continue to resolve the contract through the stable typed IDs

#### Scenario: MCP entrypoints consume repo helpers through declared module scopes

- GIVEN \[`mcp/cli/api.py`\][ref-1] or \[`mcp/__main__.py`\][ref-3] need repo-root, PYTHONPATH, or
  local work-provider runtime probe helpers
- WHEN maintainers wire those helpers into MCP entrypoints
- THEN the entrypoints MUST consume them through declared MCP runtime adapter modules instead of
  undeclared direct imports from repo-support or work-tracking helpers
- AND \[`module_dependency_contracts.toml`\][ref-2] MUST classify repo-owned inventory loaders such
  as `di_effect_tooling.repo.runbook_registry_inventory` under a declared typed module scope
- AND the module dependency contract check MUST pass without undefined same-assembly target scopes
  for those MCP surfaces

#### Scenario: strict push module scopes include concrete helper modules

- GIVEN a strict publication proof evaluates module dependency contracts
- WHEN a coordination surface imports a concrete task-branch helper module
- THEN that helper module MUST be owned by a declared typed module scope
- AND the source module scope MUST declare an allowed dependency edge to that target scope
- AND module dependency validation MUST pass without undefined same-assembly target scopes

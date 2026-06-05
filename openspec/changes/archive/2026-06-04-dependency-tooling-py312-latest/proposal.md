# Proposal: Dependency And Tooling Py312 Latest

---

## Why

The repository runtime floor is Python 3.12, but dependency and toolchain surfaces had drifted
across package metadata, generated requirements, pre-commit hooks, Docker Compose stacks, MCP
catalog packages, and CI bootstrap images. That drift makes local readiness and hosted validation
depend on older tool behavior even when Python 3.12+ supports newer stable releases.

This change brings supported dependency and tooling surfaces forward together while preserving
explicit compatibility pins where upstream constraints still prevent a safe latest-stable bump.

---

## What Changes

In scope:

- Upgrade Python package requirements, generated requirement files, and optional dependency catalog
  entries to current stable versions supported by Python 3.12+.
- Upgrade pre-commit hook revisions and external tool versions used by CI, Dockerfiles, compose
  stacks, MCP catalog projections, and npm-backed tooling.
- Record resolver-proven exceptions where latest stable is not satisfiable as of 2026-06-05.
- Validate generated files, compose configs, targeted tests, MCP projections, and fast pre-commit
  gates.

Out of scope:

- Changing the Python runtime floor or adding Python versions beyond the existing policy.
- Replacing provider integrations, compose topology, or MCP server ownership.
- Forcing upgrades that make the dependency resolver or Docker image pulls unsatisfiable.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `runtime-readiness`: subject=python312-dependency-tooling-readiness; reuse=extend; change=runtime
  and tooling dependency surfaces track latest stable versions unless a validated compatibility
  constraint requires an explicit exception
- `mcp-configuration-governance`: subject=mcp-catalog-package-version-projections; reuse=extend;
  change=tracked MCP catalog package pins and generated pkgdata/example projections track latest
  registry-compatible package versions; facet:surface=mcp

---

## Impact

- Affected code/tests:

  - `pyproject.toml`
  - `packages/*/pyproject.toml`
  - `.config/requirements/requirements-*.txt`
  - `.config/requirements/requirements-*.lock`
  - `.pre-commit-config.yaml`
  - `.pre-commit-fast.yaml`
  - `.config/tooling/mcp/catalog.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/*.json`
  - `tools/mcp/*.example.json`
  - `tools/**/docker-compose*.yml`
  - `tools/**/Dockerfile`
  - `.github/workflows/ci.yml`
  - `.gitlab-ci.yml`
  - `tests/unit/**`

- Interfaces, migrations, or operational risks:

  - Lockfiles and generated requirements change substantially, so validation must prove generated
    files remain synchronized.
  - Some latest stable candidates remain intentionally excluded: `dask` is blocked by
    `soda-core-pandas-dask`/`dask-sql`, and newer DataHub quickstart runtime images lack matching
    setup image manifests.

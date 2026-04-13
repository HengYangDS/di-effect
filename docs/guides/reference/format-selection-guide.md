# Format Selection Guide

- **Status**: Active
- **Last Updated**: 2026-04-09
- **Reference map**: [Reference Guides Index](README.md)

Back: [Guides - Reference](README.md)

## Goals

- Provide deterministic format selection for repo-authored configs and artifacts.
- Keep core parsing surface minimal and predictable.
- Preserve interoperability for external tools and schemas.

______________________________________________________________________

## Scope

- Applies to files versioned in this repo (excluding runtime artifacts under `var/`).
- Does not replace ADR-021 (config adapter boundary) or ADR-026 (serialization strategy).
- External tool formats remain tool-driven (docker-compose, dbt, Dagster).

______________________________________________________________________

## Selection Rules (Primary)

| Use Case                              | Format | Rationale                          |
| ------------------------------------- | ------ | ---------------------------------- |
| Human-authored config or manifest     | TOML   | Comments + stable diffs            |
| Machine output, schemas, locks, tests | JSON   | Deterministic + tool-friendly      |
| Tool-mandated config                  | YAML   | Ecosystem standard (tool-specific) |
| Dependency requirement manifests      | TXT    | `requirements.txt` ecosystem norm  |
| Runtime append-only diagnostic logs   | LOG    | Operational timeline under `var/`  |
| Runtime event streams                 | JSONL  | Line-delimited machine parsing     |

______________________________________________________________________

## Root Exceptions

These tool-bound files are allowed at repo root (generated files are optional):

- [`.gitlab-ci.yml`](../../../.gitlab-ci.yml) (from [`.config/ci/gitlab-ci.yml.template`](../../../.config/ci/gitlab-ci.yml.template) when GitLab CI is enabled)
- [`.pre-commit-config.yaml`](../../../.pre-commit-config.yaml)
- [`.readthedocs.yml`](../../../.readthedocs.yml)
- [`tox.ini`](../../../tox.ini)

______________________________________________________________________

## Plain Text and Runtime Formats (Strict)

- `.txt` is conditional, not a default:

  - allowed for dependency requirement manifests (`requirements.txt`);
  - allowed for snapshot fixtures under `tests/snapshots/**`;
  - allowed under `var/` for runtime evidence artifacts;
  - optional file-level exceptions are allowed only when explicitly listed in
    [`.config/tooling/repo/format_selection.toml`](../../../.config/tooling/repo/format_selection.toml) and documented in
    `.config/tooling/repo/format_exceptions.toml`.

- `.log` is runtime-only and must live under `var/`.

- `.jsonl` is runtime-only and must live under `var/`.

- `.ndjson` is not an accepted repo term or extension; use `.jsonl`.

- For narrative/project documentation, use Markdown (`.md`) instead of generic `.txt`.

- For human-authored configuration, use TOML (`.toml`) instead of `.txt`.

______________________________________________________________________

## Decision Filters

- Human vs machine authored (TOML for human, JSON for machine output).
- Required schema strictness (XSD/Proto/Avro implies non-text tooling).
- Ecosystem constraints (tool mandates override preferences).
- Diff stability and reviewability (avoid high-noise formats).
- Parser/compat cost (do not expand core parsers without SSOT/ADR approval).

______________________________________________________________________

## Decision Tree

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  S[Need format] --> A{Human edit?}
  A -->|Yes| T[TOML]
  A -->|No| B{Tool bound?}
  B -->|Yes| C[Tool format]
  B -->|No| D{Strict schema?}
  D -->|Yes| E[XML/Proto/Avro]
  D -->|No| F[JSON]
```

______________________________________________________________________

## Repo Examples

- TOML: [`pyproject.toml`](../../../pyproject.toml), [`resources/packs/examples/manifest.toml`](../../../resources/packs/examples/manifest.toml),
  [`packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml`](../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml)
- JSON: [`resources/schema/`](../../../resources/schema/), [`resources/locks/release.lock.json`](../../../resources/locks/release.lock.json),
  [`tests/snapshots/`](../../../tests/snapshots/)
- YAML: compose files under [`tools/`](../../../tools/), [`tools/dbt/dbt_project.yml`](../../../tools/dbt/dbt_project.yml),
  [`tools/dagster/dagster.yaml`](../../../tools/dagster/dagster.yaml), and per-skill
  `agents/interface.yaml` files under [`skills/`](../../../skills/README.md)

______________________________________________________________________

## Config Adapter Boundary

- Core config adapter supports TOML/JSON/.env (ADR-021).
- YAML parsing is out of core scope; if required, parse externally and map into typed configs.

______________________________________________________________________

## Dual-Format Pattern (Allowed)

- When human-friendly TOML is the source of truth and JSON is required by tooling, keep TOML
  canonical and export JSON.
- Example: [`packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml`](../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml) is
  authoritative; JSON export via [`scripts/generate/export_policy_registry_json.py`](../../../scripts/generate/export_policy_registry_json.py) writes
  [`packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.json`](../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.json).

______________________________________________________________________

## Do Not

- Do not migrate JSON schemas/locks/snapshots to TOML/YAML.
- Do not introduce YAML as a core config format.
- Do not store generated JSON under non-`var/` paths unless explicitly part of the repo contract.
- Do not introduce ad-hoc `.txt` files for notes/config; use `.md`/`.toml` by intent.
- Do not commit `.log`/`.jsonl` outside `var/`.
- Do not add new JSON outside the allowlist below without updating this guide and
  [`.config/tooling/repo/format_selection.toml`](../../../.config/tooling/repo/format_selection.toml).

______________________________________________________________________

## FAQ

**When is JSON allowed?**

JSON is allowed for schemas, locks, test snapshots, and explicit allowlist entries. For new
human-authored config, default to TOML.

**When can YAML be used?**

Only when tooling mandates it and the file lives under a tool-bound prefix.

**What if a tool requires JSON but we want human edits?**

Use the dual-format pattern: keep TOML as the source of truth and export JSON for the tool.

**When is `.txt` acceptable?**

Only for dependency requirement manifests, runtime/snapshot artifacts, or an explicitly documented
policy exception. For prose use `.md`; for configs use `.toml`.

______________________________________________________________________

## Other Formats (Conditional)

These are not default choices. Use only when active ecosystem constraints require them.

### XML

- Use only for external schema/tool contracts (XSD, SOAP, prior integrations).
- Avoid for repo-authored configs due to verbosity and diff noise.

### INI/CFG

- Suitable for minimal flat settings.
- Not expressive enough for nested config; avoid for core configs.
- Exotic config languages and legacy JSON-adjacent extensions such as `.ndjson`, `.json5`,
  `.jsonc`, `.hcl`, `.cue`, `.dhall`, `.jsonnet`, `.nickel`, `.proto`, `.avsc`, `.avdl`,
  `.fbs`, `.capnp`, and `.star` are not active repo contracts and are rejected by policy until a
  concrete use case, owner, and policy update exist.

______________________________________________________________________

## Migration Checklist

1. Identify the file owner and consumer (human, tool, or API).
1. Verify tool constraints (required format, schema expectations).
1. Choose the format via the decision filters and tree.
1. If changing format, define the source of truth and export path.
1. Update loaders/adapters (core parsers remain TOML/JSON only).
1. Add or update [`tests/snapshots/`](../../../tests/snapshots/) to lock behavior.
1. Regenerate derived artifacts and keep outputs under `var/` unless SSOT requires versioning.
1. Run `python -m scripts.checks.check_format_selection` (or `python -m scripts.run.run_policy`).
1. Run `python -m scripts.run.run_doc_checks` when doc references change.

______________________________________________________________________

## Repo Inventory (JSON)

These JSON files remain by policy (tool-bound, schema/lock, or generated artifacts).

Auto-generated table. Run `python -m scripts.sync.sync_format_selection_guide` to refresh.

<!-- format-json-allowlist:start -->

| Path                                                                                                                                                                                                | Scope  | Classification | Rationale                                                                       |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------ | -------------- | ------------------------------------------------------------------------------- |
| [`.ai/mcp/mcp.json`](../../../.ai/mcp/mcp.json)                                                                                                                                                     | file   | Tool-bound     | Local MCP client configuration.                                                 |
| [`.config/lint/markdown/mermaid.json`](../../../.config/lint/markdown/mermaid.json)                                                                                                                 | file   | Tool-bound     | Mermaid CLI config.                                                             |
| [`.config/tooling/agents/team/role-matrix.template.json`](../../../.config/tooling/agents/team/role-matrix.template.json)                                                                           | file   | Tool-bound     | Agent team role matrix template.                                                |
| [`docs/_meta/agent_manifest.json`](../../_meta/agent_manifest.json)                                                                                                                                 | file   | Generated      | DocOS stable-path and machine-doc manifest export.                              |
| [`docs/_meta/catalog.json`](../../_meta/catalog.json)                                                                                                                                               | file   | Generated      | DocOS registry and collection catalog export.                                   |
| [`packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.json`](../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.json)                                       | file   | Generated      | Export from TOML registry.                                                      |
| [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.data-platform.shared.json`](../../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.data-platform.shared.json) | file   | Generated      | Data-platform MCP segment overlay materialized from the MCP catalog SSOT.       |
| [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.docs.shared.json`](../../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.docs.shared.json)                   | file   | Generated      | Docs MCP segment overlay materialized from the MCP catalog SSOT.                |
| [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.gitlab.shared.json`](../../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.gitlab.shared.json)               | file   | Generated      | GitLab-first MCP shared overlay materialized from the MCP catalog SSOT.         |
| [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.json`](../../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.json)                                           | file   | Tool-bound     | MCP client configuration template.                                              |
| [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.memory-base.shared.json`](../../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.memory-base.shared.json)     | file   | Generated      | Memory-base MCP segment overlay materialized from the MCP catalog SSOT.         |
| [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.memory.shared.json`](../../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.memory.shared.json)               | file   | Generated      | Memory MCP segment overlay materialized from the MCP catalog SSOT.              |
| [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.shared.json`](../../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.shared.json)                             | file   | Generated      | Shared MCP client configuration overlay materialized from the MCP catalog SSOT. |
| [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.skills.shared.json`](../../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.skills.shared.json)               | file   | Generated      | Skills MCP segment overlay materialized from the MCP catalog SSOT.              |
| [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.youtrack.shared.json`](../../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.youtrack.shared.json)           | file   | Generated      | YouTrack MCP segment overlay materialized from the MCP catalog SSOT.            |
| [`resources/locks/format-compliance.baseline.json`](../../../resources/locks/format-compliance.baseline.json)                                                                                       | file   | Baseline       | Tracked format compliance baseline.                                             |
| [`resources/locks/release.lock.json`](../../../resources/locks/release.lock.json)                                                                                                                   | file   | Lock           | Deterministic machine output.                                                   |
| [`resources/packs/examples/manifest.json`](../../../resources/packs/examples/manifest.json)                                                                                                         | file   | Dual-format    | JSON export of TOML manifest.                                                   |
| [`resources/registry/resources.json`](../../../resources/registry/resources.json)                                                                                                                   | file   | Registry       | Generated resource registry.                                                    |
| [`rules/lint/module_layout.schema.json`](../../../rules/lint/module_layout.schema.json)                                                                                                             | file   | Tool artifacts | Lint schema.                                                                    |
| [`system/kernel.schema.json`](../../../system/kernel.schema.json)                                                                                                                                   | file   | Schema         | Governance kernel graph schema.                                                 |
| [`system/pivot.schema.json`](../../../system/pivot.schema.json)                                                                                                                                     | file   | Schema         | Governance pivot-registry schema.                                               |
| [`tests/allure_categories.json`](../../../tests/allure_categories.json)                                                                                                                             | file   | Tool-bound     | Allure configuration.                                                           |
| [`tools/likec4/package-lock.json`](../../../tools/likec4/package-lock.json)                                                                                                                         | file   | Tool-bound     | Node lockfile.                                                                  |
| [`tools/likec4/package.json`](../../../tools/likec4/package.json)                                                                                                                                   | file   | Tool-bound     | Node package metadata.                                                          |
| [`tools/mcp/mcp.data-platform.shared.example.json`](../../../tools/mcp/mcp.data-platform.shared.example.json)                                                                                       | file   | Generated      | Data-platform MCP segment example generated from packaged overlay.              |
| [`tools/mcp/mcp.docs.shared.example.json`](../../../tools/mcp/mcp.docs.shared.example.json)                                                                                                         | file   | Generated      | Docs MCP segment example generated from packaged overlay.                       |
| [`tools/mcp/mcp.example.json`](../../../tools/mcp/mcp.example.json)                                                                                                                                 | file   | Generated      | Base MCP template example generated from packaged template source.              |
| [`tools/mcp/mcp.gitlab.shared.example.json`](../../../tools/mcp/mcp.gitlab.shared.example.json)                                                                                                     | file   | Generated      | GitLab-first MCP shared overlay example generated from packaged overlay.        |
| [`tools/mcp/mcp.memory-base.shared.example.json`](../../../tools/mcp/mcp.memory-base.shared.example.json)                                                                                           | file   | Generated      | Memory-base MCP segment example generated from packaged overlay.                |
| [`tools/mcp/mcp.memory.shared.example.json`](../../../tools/mcp/mcp.memory.shared.example.json)                                                                                                     | file   | Generated      | Memory MCP segment example generated from packaged overlay.                     |
| [`tools/mcp/mcp.shared.example.json`](../../../tools/mcp/mcp.shared.example.json)                                                                                                                   | file   | Generated      | Shared MCP overlay example generated from packaged template source.             |
| [`tools/mcp/mcp.skills.shared.example.json`](../../../tools/mcp/mcp.skills.shared.example.json)                                                                                                     | file   | Generated      | Skills MCP segment example generated from packaged overlay.                     |
| [`tools/mcp/mcp.youtrack.shared.example.json`](../../../tools/mcp/mcp.youtrack.shared.example.json)                                                                                                 | file   | Generated      | YouTrack MCP segment example generated from packaged overlay.                   |
| `resources/schema/*.json`                                                                                                                                                                           | prefix | Schema         | JSON schemas.                                                                   |
| `rules/lint/**/*.json`                                                                                                                                                                              | prefix | Tool artifacts | Lint schemas/baselines.                                                         |
| `tests/snapshots/**/*.json`                                                                                                                                                                         | prefix | Snapshots      | Test artifacts.                                                                 |
| `tools/likec4/**/*.json`                                                                                                                                                                            | prefix | Tool-bound     | Node tooling artifacts.                                                         |
| `tools/monitoring/grafana/dashboards/*.json`                                                                                                                                                        | prefix | Tool-bound     | Grafana dashboard provisioning.                                                 |

<!-- format-json-allowlist:end -->

______________________________________________________________________

## Compliance Report

- Run `python -m scripts.run.run_compliance_report` to write
  `var/reports/compliance/format-compliance.json`.
- Tracked baseline: [`resources/locks/format-compliance.baseline.json`](../../../resources/locks/format-compliance.baseline.json).
- Add `--evidence-tag <tag>` to write `var/evidence/<tag>/compliance-report.log`.
- Diff against a baseline with
  `python -m scripts.maintenance.diff_compliance_report --baseline resources/locks/format-compliance.baseline.json`
  to write `var/reports/compliance/format-compliance-diff.json`.
- `python -m scripts.run.run_policy` generates the report during policy runs.
- JSON allowlist enforcement policy lives in [`.config/tooling/repo/format_selection.toml`](../../../.config/tooling/repo/format_selection.toml)
  and is consumed by [`scripts/checks/check_format_selection.py`](../../../scripts/checks/check_format_selection.py).

______________________________________________________________________

## Optional Exception Registry

- Path: `.config/tooling/repo/format_exceptions.toml` (create only when
  [`.config/tooling/repo/format_selection.toml`](../../../.config/tooling/repo/format_selection.toml) defines non-empty `txt.allowed_files`).

- Missing default registry means no active format exceptions.

- Purpose: track non-default format exceptions with explicit ownership and expiry.

- Required fields per `[[exceptions]]` entry:

  - `path`
  - `format`
  - `owner`
  - `reason`
  - `expires_on` (`YYYY-MM-DD`)

- Policy checks fail when:

  - the registry is malformed;
  - required fields are missing;
  - an exception is expired;
  - explicit `txt.allowed_files` exceptions are not documented in the registry.

______________________________________________________________________

## Migration Audit

- Run `python -m scripts.maintenance.format_migration_audit` to write
  `var/reports/compliance/format-migration-audit.json` and a Markdown backlog report.

- Use `--path <rel>` to scope to a subtree and `--owner <owner>` to filter by owner mapping IDs.

- The report includes owners per entry and `counts_by_owner` for triage.

- Use the backlog to prioritize JSON migrations and allowlist updates.

- `scripts.maintenance.autonomous_evolve` runs this during sync steps.

- Owner resolution source priority:

  - [`.config/tooling/repo/owners.toml`](../../../.config/tooling/repo/owners.toml) (preferred, free-form owner IDs);
  - fallback to `CODEOWNERS` if no owner registry is present.

- Use `--owner <owner-id>` for owner-scoped backlog views.

______________________________________________________________________

## CI Behavior

- `fast` and `local` policy modes run changed-scope format checks as blocking gates.

- `full` and `scheduled` policy modes run full-repo format checks as blocking gates.

- Relevant commands:

  - blocking (changed scope): `python -m scripts.checks.check_format_selection --changed-only`
  - blocking (full scope): `python -m scripts.checks.check_format_selection`

______________________________________________________________________

## Template Scaffolding

- Run `python -m scripts.maintenance.scaffold_format_templates` to generate TOML/YAML templates.
- Default output: `var/templates/format/` (add `--include-json` for JSON).
- YAML templates are tool-bound; keep outputs under [`.config/`](../../../.config/README.md),
  [`.github/`](../../../.github/), [`rules/`](../../../rules/README.md),
  [`tools/`](../../../tools/README.md), or `var/`.
- Tracked TOML example: [`docs/studies/format_templates/config.example.toml`](../../studies/format_templates/config.example.toml) (note: `var/` is not
  versioned).
- Validate templates with `python -m scripts.checks.check_format_template_schema` (report:
  `var/reports/compliance/format-template-schema.json`).

______________________________________________________________________

## Audit Cadence

- Run [RUN-59](runbook-registry.md) monthly and before each release to refresh the compliance report.
- `scripts.maintenance.autonomous_evolve` runs the compliance report during sync steps by default.
- Use evidence tags like `format-audit-YYYYMM` to keep audit history grouped.
- Use the report to decide whether any JSON migrations are required.
- Run [RUN-59B](runbook-registry.md) monthly (or alongside [RUN-59](runbook-registry.md)) to keep
  the migration backlog current.

______________________________________________________________________

## References

- [ADR-021: Configuration Adapter and Syntax Sugar
  Specification](../../adr/accepted/adr-021-config-dsl-syntax-sugar.md)
- [ADR-026: Serde Serialization Strategy](../../adr/accepted/adr-026-serialization-strategy.md)
- [CLI Config Precedence](cli-config-precedence.md)

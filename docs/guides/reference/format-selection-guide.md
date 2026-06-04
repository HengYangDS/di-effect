# Format Selection Guide

- **Status**: Active
- **Last Updated**: 2026-04-09
- **Reference map**: [Reference Guides Index](README.md)

Back: [Guides - Reference](README.md)

## Goals

- Provide deterministic format selection for repo-authored configs and artifacts.
- Keep core parsing surface minimal and predictable.
- Preserve interoperability for external tools and schemas.

---

## Scope

- Applies to files versioned in this repo (excluding runtime artifacts under `var/`).
- Does not replace ADR-021 (config adapter boundary) or ADR-026 (serialization strategy).
- External tool formats remain tool-driven (docker-compose, dbt, Dagster).

---

## Selection Rules (Primary)

| Use Case                              | Format | Rationale                          |
| ------------------------------------- | ------ | ---------------------------------- |
| Human-authored config or manifest     | TOML   | Comments + stable diffs            |
| Machine output, schemas, locks, tests | JSON   | Deterministic + tool-friendly      |
| Tool-mandated config                  | YAML   | Ecosystem standard (tool-specific) |
| Dependency requirement manifests      | TXT    | `requirements.txt` ecosystem norm  |
| Runtime append-only diagnostic logs   | LOG    | Operational timeline under `var/`  |
| Runtime event streams                 | JSONL  | Line-delimited machine parsing     |

---

## Root Exceptions

These tool-bound files are allowed at repo root (generated files are optional):

- [`.gitlab-ci.yml`](../../../.gitlab-ci.yml) (from
  [`.config/ci/templates/hosted/gitlab-ci.yml`][workflow-gitlab-ci] when GitLab CI is enabled)
- [`.pre-commit-config.yaml`](../../../.pre-commit-config.yaml)
- [`.readthedocs.yml`](../../../.readthedocs.yml)
- [`tox.ini`](../../../tox.ini)

---

## Plain Text and Runtime Formats (Strict)

- `.txt` is conditional, not a default:

  - allowed for dependency requirement manifests (`requirements.txt`);
  - allowed for snapshot fixtures under `tests/snapshots/**`;
  - allowed under `var/` for runtime evidence artifacts;
  - optional file-level exceptions are allowed only when explicitly listed in
    [`.config/tooling/repo/format_selection.toml`][policy-format-selection] and documented in
    `.config/tooling/repo/format_exceptions.toml`.

- `.log` is runtime-only and must live under `var/`.
- `.jsonl` is runtime-only and must live under `var/`.
- `.ndjson` is not an accepted repo term or extension; use `.jsonl`.
- For narrative/project documentation, use Markdown (`.md`) instead of generic `.txt`.
- For human-authored configuration, use TOML (`.toml`) instead of `.txt`.

## Retired Exact Paths

Some extensions remain valid under broad tool-bound prefixes, but a specific repository-owned file
can still be retired. Use `[files.disallowed]` in
[`.config/tooling/repo/format_selection.toml`][policy-format-selection] for exact path rejects with
migration guidance. This keeps tool-mandated YAML valid where needed while blocking retired
human-authored policy surfaces from returning under a broad prefix such as `.config/`.

---

## Decision Filters

- Human vs machine authored (TOML for human, JSON for machine output).
- Required schema strictness (XSD/Proto/Avro implies non-text tooling).
- Ecosystem constraints (tool mandates override preferences).
- Diff stability and reviewability (avoid high-noise formats).
- Parser/compat cost (do not expand core parsers without SSOT/ADR approval).

---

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

---

## Repo Examples

- TOML: [`pyproject.toml`](../../../pyproject.toml),
  [`resources/packs/examples/manifest.toml`][policy-manifest],
  [`packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml`][policy-registry]
- JSON: [`resources/schema/`](../../../resources/schema/),
  [`resources/locks/release.lock.json`](../../../resources/locks/release.lock.json),
  [`tests/snapshots/`](../../../tests/snapshots/)
- YAML: compose files under [`tools/`](../../../tools/),
  [`tools/dbt/dbt_project.yml`](../../../tools/dbt/dbt_project.yml),
  [`tools/dagster/dagster.yaml`](../../../tools/dagster/dagster.yaml), and per-skill
  `skills/*/agents/interface.yaml` files under [`skills/`](../../../skills/README.md)

---

## Config Adapter Boundary

- Core config adapter supports TOML/JSON/.env (ADR-021).
- YAML parsing is out of core scope; if required, parse externally and map into typed configs.

---

## Dual-Format Pattern (Allowed)

- When human-friendly TOML is the source of truth and JSON is required by tooling, keep TOML
  canonical and export JSON.
- Example:
  [`packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml`][policy-registry] is
  authoritative; JSON export via writes
  [`packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.json`][config-registry].

---

## Do Not

- Do not migrate JSON schemas/locks/snapshots to TOML/YAML.
- Do not introduce YAML as a core config format.
- Do not store generated JSON under non-`var/` paths unless explicitly part of the repo contract.
- Do not introduce ad-hoc `.txt` files for notes/config; use `.md`/`.toml` by intent.
- Do not commit `.log`/`.jsonl` outside `var/`.
- Do not add new JSON outside the allowlist below without updating this guide and
  [`.config/tooling/repo/format_selection.toml`][policy-format-selection].

---

## FAQ

### When is JSON allowed?

JSON is allowed for schemas, locks, test snapshots, and explicit allowlist entries. For new
human-authored config, default to TOML.

### When can YAML be used?

Only when tooling mandates it and the file lives under a tool-bound prefix.

### What if a tool requires JSON but we want human edits?

Use the dual-format pattern: keep TOML as the source of truth and export JSON for the tool.

**When is `.txt` acceptable?**

Only for dependency requirement manifests, runtime/snapshot artifacts, or an explicitly documented
policy exception. For prose use `.md`; for configs use `.toml`.

---

## Other Formats (Conditional)

These are not default choices. Use only when active ecosystem constraints require them.

### XML

- Use only for external schema/tool contracts (XSD, SOAP, prior integrations).
- Avoid for repo-authored configs due to verbosity and diff noise.

### INI/CFG

- Suitable for minimal flat settings.
- Not expressive enough for nested config; avoid for core configs.
- Exotic config languages and historical JSON-adjacent extensions such as `.ndjson`, `.json5`,
  `.jsonc`, `.hcl`, `.cue`, `.dhall`, `.jsonnet`, `.nickel`, `.proto`, `.avsc`, `.avdl`, `.fbs`,
  `.capnp`, and `.star` are not active repo contracts and are rejected by policy until a concrete
  use case, owner, and policy update exist.

---

## Migration Checklist

1. Identify the file owner and consumer (human, tool, or API).
1. Verify tool constraints (required format, schema expectations).
1. Choose the format via the decision filters and tree.
1. If changing format, define the source of truth and export path.
1. Update loaders/adapters (core parsers remain TOML/JSON only).
1. Add or update [`tests/snapshots/`](../../../tests/snapshots/) to lock behavior.
1. Regenerate derived artifacts and keep outputs under `var/` unless SSOT requires versioning.
1. Run `di-effect repo check quality format-selection` (or `di-effect policy run`).
1. Run `di-effect docs check run` when doc references change.

---

## Repo Inventory (JSON)

These JSON files remain by policy (tool-bound, schema/lock, or generated artifacts).

Auto-generated table. Run `di-effect docs sync format-selection-guide` to refresh.

<!-- format-json-allowlist:start -->

| Path                                                                                                                                                                                                | Scope  | Classification    | Rationale                                                                       |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------ | ----------------- | ------------------------------------------------------------------------------- |
| `.ai/mcp/mcp.json`                                                                                                                                                                                  | file   | Tool-bound        | Local MCP client configuration.                                                 |
| [`.config/lint/markdown/mermaid.json`](../../../.config/lint/markdown/mermaid.json)                                                                                                                 | file   | Tool-bound        | Mermaid CLI config.                                                             |
| [`.config/lint/markdown/mermaid.puppeteer.json`](../../../.config/lint/markdown/mermaid.puppeteer.json)                                                                                             | file   | Tool-bound        | Puppeteer launch config for Mermaid rendering.                                  |
| [`.config/tooling/control_plane/team/role-matrix.template.json`](../../../.config/tooling/control_plane/team/role-matrix.template.json)                                                             | file   | Tool-bound        | Agent team role matrix template.                                                |
| [`docs/_meta/agent_directives/command_plane_convergence.json`](../../_meta/agent_directives/command_plane_convergence.json)                                                                         | file   | Governance        | Active repo-wide command-plane directive payload.                               |
| [`docs/_meta/agent_harness_surface_map.json`](../../_meta/agent_harness_surface_map.json)                                                                                                           | file   | Generated         | Agent harness surface map export.                                               |
| [`docs/_meta/agent_manifest.json`](../../_meta/agent_manifest.json)                                                                                                                                 | file   | Generated         | DocOS stable-path and machine-doc manifest export.                              |
| [`docs/_meta/catalog.json`](../../_meta/catalog.json)                                                                                                                                               | file   | Generated         | DocOS registry and collection catalog export.                                   |
| [`docs/_meta/decision_record_manifest.json`](../../_meta/decision_record_manifest.json)                                                                                                             | file   | Generated         | Decision-record family and primary-record manifest export.                      |
| [`examples/governance_and_quality/external_runtime_profile/governance-profile.json`](../../../examples/governance_and_quality/external_runtime_profile/governance-profile.json)                     | file   | Example profile   | External governance runtime profile fixture used by the observe-advise example. |
| [`packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`](../../../packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json)             | file   | Generated         | Command-plane registry catalog exported for the packaged CLI surface.           |
| [`packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.json`](../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.json)                                       | file   | Generated         | Export from TOML registry.                                                      |
| [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.data-platform.shared.json`](../../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.data-platform.shared.json) | file   | Generated         | Data-platform MCP segment overlay materialized from the MCP catalog SSOT.       |
| [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.docs.shared.json`](../../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.docs.shared.json)                   | file   | Generated         | Docs MCP segment overlay materialized from the MCP catalog SSOT.                |
| [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.gitlab.shared.json`](../../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.gitlab.shared.json)               | file   | Generated         | GitLab-first MCP shared overlay materialized from the MCP catalog SSOT.         |
| [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.json`](../../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.json)                                           | file   | Tool-bound        | MCP client configuration template.                                              |
| [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.memory-base.shared.json`](../../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.memory-base.shared.json)     | file   | Generated         | Memory-base MCP segment overlay materialized from the MCP catalog SSOT.         |
| [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.memory.shared.json`](../../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.memory.shared.json)               | file   | Generated         | Memory MCP segment overlay materialized from the MCP catalog SSOT.              |
| [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.shared.json`](../../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.shared.json)                             | file   | Generated         | Shared MCP client configuration overlay materialized from the MCP catalog SSOT. |
| [`packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.skills.shared.json`](../../../packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.skills.shared.json)               | file   | Generated         | Skills MCP segment overlay materialized from the MCP catalog SSOT.              |
| [`resources/locks/cli-help-contract.lock.json`](../../../resources/locks/cli-help-contract.lock.json)                                                                                               | file   | Lock              | Tracked public CLI help semantics for framework migration parity.               |
| [`resources/locks/format-compliance.lock.json`](../../../resources/locks/format-compliance.lock.json)                                                                                               | file   | Lock              | Tracked format compliance reference snapshot.                                   |
| [`resources/locks/release.lock.json`](../../../resources/locks/release.lock.json)                                                                                                                   | file   | Lock              | Deterministic machine output.                                                   |
| [`resources/packs/examples/manifest.json`](../../../resources/packs/examples/manifest.json)                                                                                                         | file   | Dual-format       | JSON export of TOML manifest.                                                   |
| [`resources/registry/resources.json`](../../../resources/registry/resources.json)                                                                                                                   | file   | Registry          | Generated resource registry.                                                    |
| [`rules/lint/module_layout.schema.json`](../../../rules/lint/module_layout.schema.json)                                                                                                             | file   | Tool artifacts    | Lint schema.                                                                    |
| [`system/kernel.schema.json`](../../../system/kernel.schema.json)                                                                                                                                   | file   | Schema            | Governance kernel graph schema.                                                 |
| [`system/routing.schema.json`](../../../system/routing.schema.json)                                                                                                                                 | file   | Schema            | Governance subject-routing schema.                                              |
| [`tests/allure_categories.json`](../../../tests/allure_categories.json)                                                                                                                             | file   | Tool-bound        | Allure configuration.                                                           |
| [`tools/likec4/package-lock.json`](../../../tools/likec4/package-lock.json)                                                                                                                         | file   | Tool-bound        | Node lockfile.                                                                  |
| [`tools/likec4/package.json`](../../../tools/likec4/package.json)                                                                                                                                   | file   | Tool-bound        | Node package metadata.                                                          |
| [`tools/mcp/mcp.data-platform.shared.example.json`](../../../tools/mcp/mcp.data-platform.shared.example.json)                                                                                       | file   | Generated         | Data-platform MCP segment example generated from packaged overlay.              |
| [`tools/mcp/mcp.docs.shared.example.json`](../../../tools/mcp/mcp.docs.shared.example.json)                                                                                                         | file   | Generated         | Docs MCP segment example generated from packaged overlay.                       |
| [`tools/mcp/mcp.example.json`](../../../tools/mcp/mcp.example.json)                                                                                                                                 | file   | Generated         | Base MCP template example generated from packaged template source.              |
| [`tools/mcp/mcp.gitlab.shared.example.json`](../../../tools/mcp/mcp.gitlab.shared.example.json)                                                                                                     | file   | Generated         | GitLab-first MCP shared overlay example generated from packaged overlay.        |
| [`tools/mcp/mcp.memory-base.shared.example.json`](../../../tools/mcp/mcp.memory-base.shared.example.json)                                                                                           | file   | Generated         | Memory-base MCP segment example generated from packaged overlay.                |
| [`tools/mcp/mcp.memory.shared.example.json`](../../../tools/mcp/mcp.memory.shared.example.json)                                                                                                     | file   | Generated         | Memory MCP segment example generated from packaged overlay.                     |
| [`tools/mcp/mcp.shared.example.json`](../../../tools/mcp/mcp.shared.example.json)                                                                                                                   | file   | Generated         | Shared MCP overlay example generated from packaged template source.             |
| [`tools/mcp/mcp.skills.shared.example.json`](../../../tools/mcp/mcp.skills.shared.example.json)                                                                                                     | file   | Generated         | Skills MCP segment example generated from packaged overlay.                     |
| `var/reports/compliance/format-compliance.json`                                                                                                                                                     | file   | Generated         | Format compliance report generated by run_compliance_report.                    |
| `var/reports/governance/governance-mapping.json`                                                                                                                                                    | file   | Generated         | Governance mapping report generated from policy and contract inventory.         |
| `examples/var/artifacts/**/*.json`                                                                                                                                                                  | prefix | Example artifacts | Tracked example runtime artifacts used as deterministic documentation fixtures. |
| `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/extensions/*.json`                                                                                                         | prefix | Generated         | Command-plane registry extension shards packaged with the CLI catalog.          |
| `resources/schema/*.json`                                                                                                                                                                           | prefix | Schema            | JSON schemas.                                                                   |
| `rules/lint/**/*.json`                                                                                                                                                                              | prefix | Tool artifacts    | Lint schemas and custom rule artifacts.                                         |
| `tests/snapshots/**/*.json`                                                                                                                                                                         | prefix | Snapshots         | Test artifacts.                                                                 |
| `tools/likec4/**/*.json`                                                                                                                                                                            | prefix | Tool-bound        | Node tooling artifacts.                                                         |
| `tools/monitoring/grafana/dashboards/*.json`                                                                                                                                                        | prefix | Tool-bound        | Grafana dashboard provisioning.                                                 |

<!-- format-json-allowlist:end -->

---

## Compliance Report

- Run `di-effect repo governance report compliance` to write
  `var/reports/compliance/format-compliance.json`.
- Tracked reference snapshot:
  [`resources/locks/format-compliance.lock.json`][config-format-compliance-lock].
- Add `--evidence-tag <tag>` to write `var/evidence/<tag>/compliance-report.log`.
- Diff against a reference snapshot with
  `di-effect repo governance report compliance-diff --reference
  resources/locks/format-compliance.lock.json`
  to write `var/reports/compliance/format-compliance-diff.json`.
- `di-effect policy run` generates the report during policy runs.
- JSON allowlist enforcement policy lives in
  [`.config/tooling/repo/format_selection.toml`][policy-format-selection] and is consumed by
  `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/format` `selection.py`
  ([implementation][implementation-selection]).

---

## Optional Exception Registry

- Path: `.config/tooling/repo/format_exceptions.toml` (create only when
  [`.config/tooling/repo/format_selection.toml`][policy-format-selection] defines non-empty
  `txt.allowed_files`).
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

---

## Migration Audit

- Run `di-effect repo governance report format-migration` to write
  `var/reports/compliance/format-migration-audit.json` and a Markdown backlog report.
- Use `--path <rel>` to scope to a subtree and `--owner <owner>` to filter by owner mapping IDs.
- The report includes owners per entry and `counts_by_owner` for triage.
- Use the backlog to prioritize JSON migrations and allowlist updates.
- Scheduled policy/reporting workflows run this during sync steps.
- Owner resolution source priority:

  - [`.config/tooling/repo/owners.toml`](../../../.config/tooling/repo/owners.toml) (preferred,
    free-form owner IDs);
  - fallback to `CODEOWNERS` if no owner registry is present.

- Use `--owner <owner-id>` for owner-scoped backlog views.

---

## CI Behavior

- `fast` and `local` policy modes run changed-scope format checks as blocking gates.
- `full` and `scheduled` policy modes run full-repo format checks as blocking gates.
- Relevant commands:

  - blocking (changed scope): `di-effect repo check quality format-selection --changed-only`
  - blocking (full scope): `di-effect repo check quality format-selection`

---

## Template Scaffolding

- Keep generated or maintained TOML/YAML templates under governed repository roots, not under
  disposable `var/` runtime state.
- YAML templates are tool-bound; keep outputs under [`.config/`](../../../.config/README.md),
  [`.github/`](../../../.github/), [`rules/`](../../../rules/README.md), or
  [`tools/`](../../../tools/README.md).
- Tracked TOML example: [`docs/studies/format_templates/config.example.toml`][policy-config-example]
  (note: `var/` is not versioned).
- Validate templates with `di-effect repo check quality format-template-schema` (report:
  `var/reports/compliance/format-template-schema.json`).

---

## Audit Cadence

- Run [RUN-59](runbook-registry.md) monthly and before each release to refresh the compliance
  report.
- Scheduled policy/reporting workflows run the compliance report during sync steps by default.
- Use evidence tags like `format-audit-YYYYMM` to keep audit history grouped.
- Use the report to decide whether any JSON migrations are required.
- Run [RUN-59B](runbook-registry.md) monthly (or alongside [RUN-59](runbook-registry.md)) to keep
  the migration backlog current.

---

## References

- [ADR-021: Configuration Adapter and Syntax Sugar
  Specification][decision-adr-021-config-dsl-syntax-sugar]
- [ADR-026: Serde Serialization Strategy][decision-adr-026-serialization-strategy]
- [CLI Config Precedence](cli-config-precedence.md)

[config-format-compliance-lock]: ../../../resources/locks/format-compliance.lock.json
[config-registry]: ../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.json
[decision-adr-021-config-dsl-syntax-sugar]: ../../adr/accepted/adr-021-config-dsl-syntax-sugar.md
[decision-adr-026-serialization-strategy]: ../../adr/accepted/adr-026-serialization-strategy.md
[implementation-selection]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/format/selection.py
[policy-config-example]: ../../studies/format_templates/config.example.toml
[policy-format-selection]: ../../../.config/tooling/repo/format_selection.toml
[policy-manifest]: ../../../resources/packs/examples/manifest.toml
[policy-registry]: ../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml
[workflow-gitlab-ci]: ../../../.config/ci/templates/hosted/gitlab-ci.yml

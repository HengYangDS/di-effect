# Delta for Quality

---

## ADDED Requirements

### Requirement: DocOS Manifest Preserves Stable-Path Version Semantics

The DocOS agent manifest generator MUST propagate stable-path metadata fields only when the source
`stable_paths.toml` schema version declares those fields.

#### Scenario: v2 stable-path metadata is emitted to the manifest

- GIVEN `docs/_meta/stable_paths.toml` declares schema version `2`
- AND a stable-path entry contains `audience`, `freeze_level`, and `description`
- WHEN `generate_agent_manifest` runs
- THEN the generated `docs/_meta/agent_manifest.json` MUST preserve those fields for that entry

#### Scenario: v1 stable-path metadata stays minimal

- GIVEN `docs/_meta/stable_paths.toml` declares schema version `1`
- WHEN `generate_agent_manifest` runs
- THEN the generated manifest MUST omit v2-only stable-path metadata fields

### Requirement: DocOS Artifact CLI Reuses Shared Config Contracts

The DocOS artifact generation entrypoint MUST execute through the shared CLI config contract rather
than a script-local option shim.

#### Scenario: repository artifact generation runs through the shared CLI layer

- GIVEN the operator runs `python -m scripts.docs.generate_docos_artifacts`
- WHEN the command applies CLI configuration defaults
- THEN the entrypoint MUST call the shared `apply_cli_options` contract with the Typer context and
  parsed arguments

- AND the command MUST regenerate `catalog.json` and `agent_manifest.json` without raising a
  signature error

### Requirement: Documentation Size Path Exemptions Resolve from Docs Root

The doc size checker MUST load path-based exemptions from the docs root directory rather than a
non-existent subdirectory.

#### Scenario: path exemption file lives at docs root

- GIVEN a `.size_exemptions.txt` file at the docs root directory
- WHEN the doc size checker runs
- THEN all listed paths MUST be excluded from size enforcement

### Requirement: Opaque Stage Marker Gate Scans Canonical Target Paths Only

The opaque stage marker gate MUST scan only canonical tracked target paths and MUST NOT retain
removed legacy path aliases.

#### Scenario: legacy planning aliases are removed from the target set

- GIVEN legacy aliases such as `docs/planning/ir/01_IR_EXECUTION_PLAN` and `docs/planning/02` are
  no longer canonical tracked paths

- WHEN the opaque stage marker gate enumerates its target set
- THEN it MUST scan only canonical tracked files or directories
- AND missing legacy aliases MUST NOT remain in the target list

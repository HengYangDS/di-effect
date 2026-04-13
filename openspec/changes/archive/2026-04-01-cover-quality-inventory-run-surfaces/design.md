# Design: Cover Quality Inventory Run Surfaces

______________________________________________________________________

## Problem

`check_quality_tooling_inventory` currently fails because the script-coverage model omits two real
canonical entry surfaces:

1. tracked hosted CI templates
1. the runbook registry CLI inventory block

The missing evidence is concrete:

- `scripts/run/run_mcp_smoke.py` is executed by tracked GitHub Actions and GitLab CI templates
- `scripts/run/run_youtrack_admin_recovery.py` is published through the runbook registry as a
  canonical manual recovery command

The current implementation forces these to appear as uncovered run debt even though the repository
already governs them. That pushes the system toward waivers instead of eliminating false negatives.

______________________________________________________________________

## Goals

- Make quality inventory coverage match the repository's real canonical entry surfaces.
- Keep zero-uncovered-runs as the target; do not widen thresholds or add waivers.
- Reuse existing tracked parsers/policies where they already define canonical surface boundaries.
- Keep the model bounded so arbitrary prose mentions never count as coverage.

______________________________________________________________________

## Decisions

### 1. Treat tracked CI templates as direct proof-entry surfaces

The collector will read the tracked GitHub/GitLab CI template sources declared by
`ci_template_consistency_policy` and extract `scripts.checks.*` / `scripts.run.*` references from
their command text.

Rationale:

- Hosted CI is a real proof surface, not secondary documentation.
- `run_mcp_smoke.py` exists precisely to be executed from hosted CI with repo bootstrap semantics.
- The repository already maintains these template paths through a tracked policy module, so the
  coverage collector can bind to an existing SSOT instead of inventing new paths.

### 2. Treat the runbook CLI inventory block as a direct operator-entry surface

The collector will count script references published in the runbook registry CLI inventory block as
direct coverage evidence for manual operator commands.

Rationale:

- The runbook registry is the SSOT for exact command forms.
- `run_youtrack_admin_recovery.py` is an operator-facing recovery entrypoint and is already
  published there.
- Parsing only the CLI inventory block keeps the evidence surface intentional and machine-curated.

### 3. Extract shared runbook inventory parsing into a repo helper

Runbook CLI inventory parsing will move into a shared repo module that both the MCP runbook server
and the quality inventory coverage collector can reuse.

Rationale:

- The current parser lives as a private helper inside the MCP server module.
- Reusing that private helper directly would create an inverted dependency from repo governance code
  into one server implementation detail.
- A repo-level shared helper preserves SSOT and removes duplicate markdown-table parsing rules.

### 4. Keep the model intentionally narrow

The collector will not scan arbitrary docs, READMEs, or free-form markdown for coverage.

Rationale:

- Coverage evidence must come from canonical orchestration surfaces, not incidental mentions.
- Limiting the docs surface to the runbook CLI inventory block prevents accidental overcounting and
  preserves trust in uncovered-script reports.

______________________________________________________________________

## Validation Plan

- Add regression coverage showing CI template commands cover `run_mcp_smoke.py`.
- Add regression coverage showing runbook CLI inventory entries cover
  `run_youtrack_admin_recovery.py`.
- Regenerate quality tooling inventory artifacts and verify uncovered run scripts converge to zero.
- Run `python -m scripts.checks.check_quality_tooling_inventory`.
- Run `openspec validate --changes`.

# Proof Lane Execution Specification

---

## Purpose

How proof lanes execute safely, batch work, and verify end-to-end operational flows.

---

## Requirements

### Requirement: Pre-commit Uses a Safe File-Scoped Fast Path

The repository pre-commit hook MUST prefer explicit file-scoped execution only when staged files do not overlap unstaged working-tree edits.

#### Scenario: No staged or unstaged overlap

- GIVEN a commit with staged files that have no overlapping unstaged edits
- WHEN `.githooks/pre-commit` selects its execution mode
- THEN it MUST invoke the file-scoped fast path
- AND the hook reports that the fast path was used

#### Scenario: Overlap forces staged-index fallback

- GIVEN staged files that also have unstaged working-tree edits
- WHEN the pre-commit hook evaluates the target set
- THEN it MUST fall back to staged-index execution
- AND changed-file manifest synchronization remains correct after autofixes

#### Scenario: Windows argv limit forces staged-index fallback

- GIVEN staged files with no unstaged overlap
- AND the file-scoped pre-commit command would exceed the Windows process argv limit
- WHEN `.githooks/pre-commit` selects its execution mode
- THEN it MUST fall back to staged-index execution
- AND the hook reports that file-scoped mode was unsafe for the platform

### Requirement: Changed-Only Hook Batches Respect Stable Package Boundaries

Changed-only Python hook execution MUST batch targets by a stable package boundary when it cannot safely run on exact file arguments alone.

#### Scenario: Hook run spans multiple package files

- GIVEN a changed-only hook invocation with Python files from multiple packages
- WHEN target batches are computed
- THEN the batcher MUST group the files by `packages/<name>` boundaries
- AND the hook runtime avoids oversized single-process analysis graphs

### Requirement: Opportunity Sync Full-Chain Verification

Opportunity sync pipelines MUST be validated through a full collect->score->select->sync->verify cycle before declaring run-mode operational readiness.

#### Scenario: Refactor and skill opportunity sync via control-plane

- GIVEN a restored gate baseline after P0 recovery
- WHEN the operator runs `sync_refactor_opportunity_tasks --work-provider control_plane --apply`
- THEN at least one opportunity MUST be successfully created in the control-plane
- AND the output artifact MUST report apply=True with failed_count=0

### Requirement: Docker-Backed Hook Lanes Resolve Canonical Tools Env

Docker-backed git hook lanes MUST resolve the canonical repository tools env file before any Docker Compose command needed to inspect, start, or execute the gate service.

#### Scenario: Local tools env overlay is available

- GIVEN `.config/env/tools/.env.tools.local` exists
- WHEN `pre-commit` or `pre-push` builds its Docker Compose command
- THEN the hook MUST pass that file as the compose env source
- AND the gate MUST use the tracked local overlay values for compose interpolation

#### Scenario: Tracked example defaults provide the fallback

- GIVEN `.config/env/tools/.env.tools.local` is absent
- AND `.config/env/tools/.env.tools.example` exists
- WHEN the hook builds its Docker Compose command
- THEN the hook MUST fall back to the tracked example env file
- AND contributors MUST NOT need to export tracked autonomy defaults into the process environment

#### Scenario: Compose subcommands reuse one resolved env source

- GIVEN a hook needs to run `docker compose ps`, `docker compose up`, and `docker compose exec`
- WHEN it builds those commands from the shared compose command helper
- THEN each command MUST use the same resolved canonical env file
- AND setup hints emitted by the hook MUST reference the same env-loading contract

### Requirement: OpenSpec Full-Chain Drill Exercises CLI, MCP, And Runtime Contracts

The repository MUST provide one retained OpenSpec full-chain drill that reuses official CLI validation, official schema and template surfaces, native MCP smoke, bridge-status capture, and runtime contract checks as one portable verification chain.

#### Scenario: Drill composes official CLI and real MCP proof

- GIVEN a maintainer runs the retained OpenSpec full-chain drill
- WHEN the drill executes its reusable steps
- THEN it MUST call official OpenSpec CLI validation surfaces and the tracked MCP smoke surface for the `openspec` server
- AND the retained MCP proof MUST include an actual `openspec` MCP tool invocation rather than a readiness snapshot alone

#### Scenario: Drill reuses official schema and template surfaces

- GIVEN the repository publishes a project-local OpenSpec schema and tracked templates
- WHEN the retained drill verifies workflow readiness
- THEN it MUST call official surfaces such as `openspec schema which`, `openspec schema validate`, and `openspec templates --schema di-effect-spec-driven --json`
- AND the drill MUST treat failures in those official schema or template surfaces as blocking evidence

#### Scenario: Drill retains bridge-status evidence separately

- GIVEN the retained drill verifies MCP bridge behavior
- WHEN it records supporting evidence
- THEN it MUST retain bridge-status metadata as a separate diagnostic artifact or report section
- AND bridge-status evidence MUST remain distinguishable from the actual MCP invocation evidence

#### Scenario: Drill reuses runtime contract validation

- GIVEN the repository publishes Docker and runtime contracts for OpenSpec-capable tooling
- WHEN the retained drill verifies runtime readiness
- THEN it MUST reuse the existing runtime contract check surface
- AND the retained drill MUST include the outcome in its consolidated verdict

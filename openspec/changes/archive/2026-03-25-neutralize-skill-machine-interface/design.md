# Design: Neutralize Skill Machine Interface

______________________________________________________________________

## Context

The repository already enforces two important invariants correctly: live workflow truth is
kept under `openspec/` plus tracked `skills/`, and vendor-specific roots such as `.codex/`
or another backend-named root are not allowed back into current-truth guidance. The remaining leak is the
tracked machine-readable skill contract itself: it still uses backend-named filenames such
as `agents/openai.yaml` as the canonical path.

That path is now embedded across multiple surfaces: skill folders, DocOS registry entries,
generated manifests, machine-doc schemas, maintenance automation, and tests. Because the
filename is canonical rather than optional, the repository still encodes one backend into
its shared skill contract even after removing vendor roots from the workflow layer.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- define one backend-neutral canonical machine interface for tracked skills;
- keep official OpenSpec CLI semantics and tracked `skills/` truth unchanged in role;
- reuse existing validation and manifest machinery instead of inventing a new skill registry;
- make backend-specific wrappers optional consumers rather than tracked truth;
- migrate affected inventories, scripts, and tests in one coherent change.

**Non-Goals:**

- add tracked Codex, OpenAI, or other vendor-specific wrapper files as a second canonical layer;
- redesign the skill payload shape beyond its current display-name, summary, and default-prompt contract;
- expand this change into unrelated DocOS registry cleanup.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`
  - `openspec status --change <slug> --json`
  - `openspec instructions <artifact> --change <slug> --json`
  - `openspec validate`

- Repo-local extensions retained:

  - `skills/` as the tracked repository skill layer
  - DocOS registry plus generated `catalog.json` and `agent_manifest.json`
  - existing machine-doc checks, sidecar checks, and backend-neutrality validation

- Rejected parallel workflow:

  - keeping `agents/openai.yaml` as canonical while adding a second neutral file, because that would create two competing truth surfaces for one skill contract;
  - introducing tracked per-backend wrappers under repo truth, because that would reintroduce backend-specific canonical ownership instead of one shared interface.

______________________________________________________________________

## Decisions

- Canonical tracked skill machine docs move to `skills/<skill>/agents/interface.yaml`.
  Rationale: the filename itself must be backend-neutral if the repository claims the skill
  contract is shared across hosts.
- The interface payload shape remains the existing `interface.display_name`,
  `interface.short_description`, and `interface.default_prompt` contract.
  Rationale: the problem is backend-biased canonical naming, not missing expressive power.
- Existing validation and manifest machinery will be extended, not replaced.
  Rationale: `check_agent_backend_contract`, machine-doc schema validation, sidecar checks,
  registry-based manifest generation, and task-sync candidate-file logic already own the
  right enforcement boundary.
- Backend-specific wrappers are treated as optional local consumers of `interface.yaml`.
  Rationale: this preserves multi-backend compatibility without letting one backend's file
  naming convention become repository truth.
- The repository will reject backend-specific canonical skill interface paths in live truth.
  Rationale: without a gate, the neutral contract will regress through path drift in skills,
  registry entries, or generated manifests.

______________________________________________________________________

## Risks / Trade-offs

- Renaming canonical interface files touches many tracked surfaces at once.
  Mitigation: perform the migration in one change and regenerate dependent inventories in the
  same session.
- Some local tooling may still expect `agents/openai.yaml`.
  Mitigation: repository truth changes now; host-specific consumers should derive wrappers
  from `interface.yaml` outside tracked truth.
- Dirty DocOS files in the working tree increase merge risk.
  Mitigation: edit only the skill-interface-specific entries and avoid unrelated normalization.

______________________________________________________________________

## Migration Plan

- Author live spec deltas for agentic, governance, and quality.
- Rename tracked skill interface files and sidecars from `openai.yaml` to `interface.yaml`.
- Update skill docs, schema mappings, registry entries, generated manifests, and maintenance scripts.
- Extend existing validation so backend-specific canonical interface filenames fail.
- Run focused tests/checks for backend-neutrality, machine-doc schema, sidecars, and manifest generation.

______________________________________________________________________

## Open Questions

- Whether future host-specific exports should stay entirely untracked or be generated from
  `interface.yaml` into a separate non-canonical output surface.

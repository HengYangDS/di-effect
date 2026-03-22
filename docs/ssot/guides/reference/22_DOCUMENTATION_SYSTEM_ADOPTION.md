# Documentation System Adoption Contract

- **Status**: Active
- **Last Updated**: 2026-03-22
- **Reference map**: [Reference Guides Index](README.md)
- **Back**: [Guides - Reference](README.md)

---

## Purpose

Declare the **project-level canonical adoption** of the documentation operating model so that the
repository has a stable Markdown contract answering four questions without ambiguity:

1. Which DocOS documents are canonical?
2. Which documents are reusable mechanism vs. repository-specific instantiation?
3. Which non-`docs/` assets are part of the governed documentation surface?
4. Which items are implementation blueprints, not the canonical operating contract?

This document is intentionally repository-specific. It turns the reusable operating model into a
clear adoption contract for this repository.

---

## Canonical Set

The canonical documentation-system set for this repository is:

| Role | Canonical artifact | Why it exists |
| --- | --- | --- |
| General mechanism | [`21_DOCUMENTATION_OPERATING_MODEL.md`](21_DOCUMENTATION_OPERATING_MODEL.md) | reusable documentation operating model that can be adopted by other repositories |
| Repository adoption contract | `22_DOCUMENTATION_SYSTEM_ADOPTION.md` | defines how the reusable model is instantiated here |
| Repository rollout blueprint | [`../../../local-first-decoupling-blueprint/03_DOCOS_DESIGN.md`](../../../local-first-decoupling-blueprint/03_DOCOS_DESIGN.md) | records the repository-specific restructuring blueprint and migration logic |
| OpenSpec workflow contract | [`12_SPEC_WORKFLOW.md`](12_SPEC_WORKFLOW.md) | defines how spec/change lifecycle integrates with repository governance |
| Agent authority entry | `rules/agents/AGENTS.md` | gives Agents stable authority order and required reading |

These documents serve different roles and must not be collapsed into a single oversized file.

---

## Sedimented Project Contract

The following points are now considered formally sedimented in the project surface:

1. **The reusable mechanism is canonical**.
   - `21_DOCUMENTATION_OPERATING_MODEL.md` is the general Documentation Operating Model.
   - It is no longer a temporary design note.
2. **The project-specific adoption is canonical**.
   - This document is the repository adoption contract.
   - It explains how the general model is applied here.
3. **The blueprint remains an implementation blueprint**.
   - `03_DOCOS_DESIGN.md` remains the local migration and restructuring blueprint.
   - It is normative for rollout sequencing, but it is not the reusable cross-project mechanism.
4. **OpenSpec remains the normative spec/change layer**.
   - `openspec/` is not replaced by DocOS.
   - DocOS consumes OpenSpec outputs and governs discoverability, indexing, and compatibility.
   - OpenSpec artifacts, work-tracking provider state, and runtime validation evidence are three
     different surfaces and must not be collapsed into one control bucket.
5. **Non-`docs/` documentation assets are governed assets**.
   - `rules/`, `skills/`, `openspec/`, package READMEs, tool READMEs, example docs, and selected
     machine-doc surfaces belong to the governed documentation system.
6. **Reusable DocOS capability belongs in packages before scripts**.
   - Shared DocOS control-plane logic should live under package modules such as
     `di_effect_tooling.docs.*`.
   - Repository scripts remain thin entrypoints for orchestration, rollout sequencing, and
     operator-facing execution.

---

## Repository Documentation Zones

This repository adopts the following physical zones as first-class documentation zones:

| Zone | Status in this repository | Canonical role |
| --- | --- | --- |
| `docs/` | canonical | portal-oriented project documentation hub |
| `rules/` | canonical | operational authority and Agent entrypoints |
| `skills/` | canonical | capability-local documentation + machine docs |
| `openspec/` | canonical | normative specification/change corpus |
| `packages/` | governed | package-local explanatory surfaces |
| `examples/` | governed | example-local narrative surfaces |
| `tools/` | governed | tool-local onboarding and operating notes |
| root / workflow templates / `.config/` | governed | collaboration and governance surfaces |

`var/` is explicitly excluded from the design-input documentation system unless a specific artifact
is intentionally promoted into a durable knowledge asset.

The repository also uses two adjacent planes that must integrate with, but remain distinct from,
DocOS:

| Adjacent plane | Canonical implementation here | Why it stays separate |
| --- | --- | --- |
| Work-tracking control plane | YouTrack single-master policy with GitLab collaboration/mirroring surfaces | owns execution state, review flow, ownership, and delivery coordination |
| Run plane | Docker-first runtime, workers, CI, and command execution | owns executable realization and runtime proof |

DocOS links these planes through contracts and discoverability; it does not replace them.

---

## What Counts as Fully Sedimented

A documentation decision or operating rule is considered sedimented only when all of the following
are true:

1. it exists in a canonical Markdown document,
2. it is indexed from the relevant reference surface,
3. it is registered in the documentation registry when the registry governs that area,
4. it is discoverable from generated documentation views,
5. its boundary relative to blueprint, runbook, and OpenSpec material is explicit.
6. its boundary relative to work-tracking control-plane state and Docker/runtime evidence is
   explicit.

For this repository, the DocOS core now meets that bar through the relationship among:

- `21_DOCUMENTATION_OPERATING_MODEL.md`,
- `22_DOCUMENTATION_SYSTEM_ADOPTION.md`,
- `03_DOCOS_DESIGN.md`,
- `12_SPEC_WORKFLOW.md`, and
- `rules/agents/AGENTS.md`.

---

## What Is Not Canonical DocOS Contract

The following are important, but they are **not** the canonical DocOS operating contract:

- rollout scripts and automation entrypoints,
- generated views such as `docs/_generated/*`,
- blueprint-only migration sequencing,
- archived planning material,
- OpenSpec change folders used for implementation history.

They remain part of the broader governed system, but they do not replace the canonical contract.

---

## Required Consistency Rules

Any future DocOS or documentation-governance change in this repository must preserve these rules:

1. do not reintroduce an ad-hoc parallel DocOS definition outside the canonical set,
2. do not let blueprint content silently become the only source of truth,
3. do not centralize co-located documentation purely for cosmetic directory cleanup,
4. do not expand custom control-plane logic where mature tooling already solves the problem,
5. do not break Agent stable entrypaths without updating the declared authority surface,
6. do not let repository scripts become the only home of reusable DocOS logic,
7. do not mix OpenSpec truth, work-tracking truth, and runtime truth into a single pseudo-SSOT.

---

## Operational Use

Use the canonical set in the following way:

1. read `21_DOCUMENTATION_OPERATING_MODEL.md` for the general mechanism,
2. read this document for the repository adoption contract,
3. read `03_DOCOS_DESIGN.md` for restructuring and migration logic,
4. read `12_SPEC_WORKFLOW.md` when a change affects specs/change lifecycle,
5. read `rules/agents/AGENTS.md` when the consumer is an Agent or an Agent-integrated workflow,
6. read the repository governance / work-tracking control-plane material when the change crosses
   YouTrack, GitLab, or delivery-state boundaries,
7. read Docker/runtime operation material when the change affects executable validation or worker
   behavior.

That separation keeps the system reusable, explicit, and maintainable.

# Change Template

Each change is a **folder** under `openspec/changes/`, not a flat file.

---

## Folder Structure

```text
openspec/changes/<slug>/
├── .openspec.yaml              # Change metadata (required)
├── proposal.md                 # Why and what (required)
├── tasks.md                    # Implementation checklist (required)
├── design.md                   # How — technical approach (required for cross-boundary or new-capability work)
└── specs/                      # Delta specs (required for valid active changes)
    └── <capability>/
        └── spec.md             # ADDED / MODIFIED / REMOVED / RENAMED requirements
```

---

## Completeness Requirements

Every active change folder **must** contain at least:

1. `.openspec.yaml` — change metadata (schema, created date)
1. `proposal.md` — why, what changes, and impacted capabilities
1. `tasks.md` — implementation checklist with checkboxes
1. `specs/<capability>/spec.md` — at least one delta spec with requirement/scenario coverage

Additionally, `design.md` is **required** when the change involves:

- Architecture or cross-package boundary changes
- Control-plane or agent protocol changes
- New machine-doc schemas or stable-path changes
- A new top-level OpenSpec capability

Delta specs under `specs/<capability>/spec.md` are required for repo-local active
changes because `openspec validate <slug>` and the local completeness gate both
expect at least one delta.

The `check_openspec_change_completeness` gate enforces these rules.

---

## Change Metadata (.openspec.yaml)

Every change folder must include `.openspec.yaml`:

```yaml
schema: spec-driven
created: 2026-03-21
```

The `schema` field determines which artifact workflow applies. If omitted, the
project default from `openspec/config.yaml` is used.

---

## Creating a Change

Use the official OpenSpec / Codex flow:

```bash
openspec new change <slug>
openspec status --change <slug> --json
openspec instructions proposal --change <slug> --json
```

Or use the generated Codex bridge after `openspec init --tools codex`:

```text
/opsx:propose <slug>
/opsx:apply <slug>
/opsx:archive <slug>
```

On the current CLI, `openspec new change <slug>` only seeds the folder and
metadata. The remaining artifacts are filled in through the official instructions
flow, the local generated `.codex/skills/openspec-*` bridge, the tracked
`skills/di-effect-openspec-workflow/` guidance, or manual authoring from this
template set.

---

## Project Configuration

The project uses `openspec/config.yaml` to set defaults:

- **Default schema**: `spec-driven` (no need for `--schema` on every command)
- **Context**: Project-specific context injected into all AI prompts
- **Rules**: Per-artifact rules

See `openspec/config.yaml` for current settings.

---

## proposal.md Template

```markdown
# Proposal: <Title>

## Why
<Why this change is needed>

## What Changes
In scope:
- <item>

Out of scope:
- <item>

## Capabilities

### New Capabilities
- `<name>`: <brief description>

### Modified Capabilities
- `<existing-name>`: <what requirement is changing>

## Impact
- Affected code/tests:
  - <path>
- Risks or migrations:
  - <item>
```

---

## tasks.md Pattern

The status block is for humans. The checkbox list is the machine-readable progress
surface used by `openspec list`.

- Add a short `## Status` summary.
- Keep implementation work as checkbox items.
- If proposal/spec/design scaffolding is already complete, record that in a leading
  checked `Change Preparation` section instead of leaving CLI progress at `0/x`.

---

## Delta Spec Template

```markdown
# Delta for <Capability>

## ADDED Requirements

### Requirement: <Name>
The system MUST <behavior>.

#### Scenario: <Name>
- GIVEN <precondition>
- WHEN <action>
- THEN <result>

## MODIFIED Requirements

### Requirement: <Name>
<Updated behavior> (Previously: <old behavior>)

## RENAMED Requirements

### Requirement: <Old Name>
- FROM: <old name>
- TO: <new name>

## REMOVED Requirements

### Requirement: <Name>
- Reason: <why removed>
- Migration: <what to use instead>
```

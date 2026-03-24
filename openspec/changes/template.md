# Change Template

Each change is a **folder** under `openspec/changes/`, not a flat file.

## Folder Structure

```
openspec/changes/<slug>/
├── .openspec.yaml        # Change metadata (required)
├── proposal.md           # Why and what (required)
├── tasks.md              # Implementation checklist (required)
├── design.md             # How — technical approach (required for cross-boundary changes)
└── specs/                # Delta specs (required for valid active changes)
    └── <domain>/
        └── spec.md       # ADDED / MODIFIED / REMOVED requirements
```

## Completeness Requirements

Every active change folder **must** contain at least:

1. `.openspec.yaml` — change metadata (schema, created date)
2. `proposal.md` — why, what changes, and impact
3. `tasks.md` — implementation checklist with checkboxes
4. `specs/<domain>/spec.md` — at least one delta spec with requirement/scenario coverage

Additionally, `design.md` is **required** when the change involves:
- Architecture or cross-package boundary changes
- Control-plane or Agent protocol changes
- New machine-doc schemas or stable-path changes

Delta specs under `specs/<domain>/spec.md` are required for repo-local active
changes because `openspec validate <slug>` and the local completeness gate both
expect at least one delta.

The `check_openspec_change_completeness` gate enforces these rules.

## Change Metadata (.openspec.yaml)

Every change folder must include `.openspec.yaml`:

```yaml
schema: spec-driven
created: 2026-03-21
```

The `schema` field determines which artifact workflow applies. If omitted, the
project default from `openspec/config.yaml` is used.

## Creating a Change

Use the OpenSpec slash commands (OPSX):

```
/opsx:propose <slug>      # Repo-local scaffold for proposal + follow-on artifacts
/opsx:apply               # Implements tasks
/opsx:archive             # Merges deltas into specs, moves to archive
```

Or use the expanded workflow for more control:

```
/opsx:explore             # Research before proposing
/opsx:new <artifact>      # Create a specific artifact
/opsx:continue            # Resume work on an artifact
/opsx:ff                  # Fast-forward: generate remaining artifacts
/opsx:verify              # Verify completeness before archive
/opsx:sync                # Sync specs after implementation
```

Or use CLI equivalents:

```bash
openspec new change <slug>           # Create change folder and .openspec.yaml
openspec new change <slug> --schema <name>  # Create with an explicit schema
openspec instructions proposal --change <slug>  # Show proposal authoring instructions
openspec show <slug>                 # Show change details
openspec validate <slug>             # Validate artifact completeness
openspec archive <slug>              # Archive completed change
```

On the current CLI, `openspec new change <slug>` only seeds the folder and
metadata. The remaining artifacts are filled in through `/opsx:*` flows or by
creating files manually from this template set.

## Project Configuration

The project uses `openspec/config.yaml` to set defaults:
- **Default schema**: `spec-driven` (no need for `--schema` on every command)
- **Context**: Project-specific context injected into all AI prompts
- **Rules**: Per-artifact generation rules

See `openspec/config.yaml` for current settings.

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

## Impact
- Affected specs:
  - `openspec/specs/<domain>/spec.md`
- Affected code/tests:
  - <path>
- Risks or migrations:
  - <item>

## Design Notes
<High-level technical approach>
```

## tasks.md Pattern

The status block is for humans. The checkbox list is the machine-readable progress
surface used by `openspec list`.

- Add a short `## Status` summary.
- Keep implementation work as checkbox items.
- If proposal/spec/design scaffolding is already complete, record that in a leading
  checked `Change Preparation` section instead of leaving CLI progress at `0/x`.

## Delta Spec Template

```markdown
# Delta for <Domain>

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

## REMOVED Requirements

### Requirement: <Name>
(Reason for removal)
```

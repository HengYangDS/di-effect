# Change Template

Each change is a **folder** under `openspec/changes/`, not a flat file.

## Folder Structure

```
openspec/changes/<slug>/
├── .openspec.yaml        # Change metadata (required)
├── proposal.md           # Why and what (required)
├── tasks.md              # Implementation checklist (required)
├── design.md             # How — technical approach (required for cross-boundary changes)
└── specs/                # Delta specs (recommended)
    └── <domain>/
        └── spec.md       # ADDED / MODIFIED / REMOVED requirements
```

## Completeness Requirements

Every active change folder **must** contain at least:

1. `.openspec.yaml` — change metadata (schema, created date)
2. `proposal.md` — intent, scope, approach
3. `tasks.md` — implementation checklist with checkboxes

Additionally, `design.md` is **required** when the change involves:
- Architecture or cross-package boundary changes
- Control-plane or Agent protocol changes
- New machine-doc schemas or stable-path changes

Delta specs under `specs/<domain>/spec.md` are **recommended** when domain
requirements are affected.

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
/opsx:propose <slug>      # Creates folder with proposal + artifacts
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
openspec new change <slug>           # Create change folder
openspec new change <slug> --all     # Create with all artifacts
openspec show <slug>                 # Show change details
openspec validate <slug>             # Validate artifact completeness
openspec archive <slug>              # Archive completed change
```

## Project Configuration

The project uses `openspec/config.yaml` to set defaults:
- **Default schema**: `spec-driven` (no need for `--schema` on every command)
- **Context**: Project-specific context injected into all AI prompts
- **Rules**: Per-artifact generation rules

See `openspec/config.yaml` for current settings.

## proposal.md Template

```markdown
# Proposal: <Title>

## Intent
<Why this change is needed>

## Scope
In scope:
- <item>

Out of scope:
- <item>

## Approach
<High-level technical approach>

## Affected Specs
- `openspec/specs/<domain>/spec.md`
```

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

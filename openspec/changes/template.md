# Change Template

Each change is a **folder** under `openspec/changes/`, not a flat file.

## Folder Structure

```
openspec/changes/<slug>/
├── .openspec.yaml        # Change metadata (optional)
├── proposal.md           # Why and what (required)
├── tasks.md              # Implementation checklist (required)
├── design.md             # How — technical approach (required for cross-boundary changes)
└── specs/                # Delta specs (recommended)
    └── <domain>/
        └── spec.md       # ADDED / MODIFIED / REMOVED requirements
```

## Completeness Requirements

Every active change folder **must** contain at least:

1. `proposal.md` — intent, scope, approach
2. `tasks.md` — implementation checklist with checkboxes

Additionally, `design.md` is **required** when the change involves:
- Architecture or cross-package boundary changes
- Control-plane or Agent protocol changes
- New machine-doc schemas or stable-path changes

Delta specs under `specs/<domain>/spec.md` are **recommended** when domain
requirements are affected.

The `check_openspec_change_completeness` gate enforces these rules.

## Creating a Change

Use the OpenSpec slash commands:

```
/opsx:propose <slug>      # Creates folder with proposal + artifacts
/opsx:apply               # Implements tasks
/opsx:archive             # Merges deltas into specs, moves to archive
```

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

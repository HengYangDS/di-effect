# Change Template

Each change is a **folder** under `openspec/changes/`, not a flat file.

## Folder Structure

```
openspec/changes/<slug>/
├── .openspec.yaml        # Change metadata (optional)
├── proposal.md           # Why and what (required)
├── design.md             # How — technical approach (optional)
├── tasks.md              # Implementation checklist (optional)
└── specs/                # Delta specs (optional)
    └── <domain>/
        └── spec.md       # ADDED / MODIFIED / REMOVED requirements
```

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

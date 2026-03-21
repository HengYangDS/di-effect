# Specs

Specs are the **source of truth** for system behavior. They describe what the system
does using structured requirements and scenarios, following the
[OpenSpec concepts](https://github.com/Fission-AI/OpenSpec/blob/main/docs/concepts.md).

## Organization

Specs are organized by **domain** — logical groupings that match system boundaries:

```
openspec/specs/
├── governance/spec.md      # Repo governance, SDD workflow, doc lifecycle
├── architecture/spec.md    # Layer boundaries, dependency rules, modeling
├── quality/spec.md         # Test coverage, CI gates, documentation build
└── agentic/spec.md         # Control plane, provider boundary, Docker runtime
```

Add new domains as the system grows. Each domain has exactly one `spec.md`.

## Format

Specs use the OpenSpec official format — Requirements with Scenarios:

```markdown
### Requirement: <Name>
The system MUST/SHALL/SHOULD <behavior>.

#### Scenario: <Name>
- GIVEN <precondition>
- WHEN <action>
- THEN <expected result>
```

Use RFC 2119 keywords: **MUST/SHALL** (absolute), **SHOULD** (recommended), **MAY** (optional).

## How Specs Evolve

Specs grow via **delta specs** inside change folders:

1. A change proposes ADDED / MODIFIED / REMOVED requirements in `changes/<slug>/specs/<domain>/spec.md`
2. On archive, deltas merge into the main `specs/<domain>/spec.md`

Never edit `specs/<domain>/spec.md` directly for non-trivial changes — use the change workflow.

## See Also

- [OpenSpec Getting Started](https://github.com/Fission-AI/OpenSpec/blob/main/docs/getting-started.md)
- [Spec Workflow](../../docs/ssot/guides/reference/12_SPEC_WORKFLOW.md)

# Delta for architecture-modeling

---

## MODIFIED Requirements

### Requirement: Architecture Graph Workflow Emits Stable CI Diagnostics

The architecture graph workflow MUST call owned graph-tool command runtimes through their canonical
argument-shape contract, MUST persist a structured architecture summary for skipped and failed graph
steps, and MUST keep third-party analyzer chatter below warning level while preserving warnings and
errors.

#### Scenario: pyan handles Python 3.12 generic type-parameter scopes

- GIVEN the architecture graph workflow analyzes Python 3.12 generic classes with pyan
- WHEN the stdlib symbol table exposes PEP 695 type-parameter scopes as duplicate class segments
- THEN the pyan adapter MUST project those scopes to the function namespace form pyan expects
- AND full architecture graph generation MUST complete without skipping pyan

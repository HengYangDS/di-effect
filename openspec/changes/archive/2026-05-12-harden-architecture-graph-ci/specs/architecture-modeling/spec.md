# Delta for architecture-modeling

---

## ADDED Requirements

### Requirement: Architecture Graph Workflow Emits Stable CI Diagnostics

The architecture graph workflow MUST call owned graph-tool command runtimes through their canonical
argument-shape contract, MUST persist a structured architecture summary for skipped and failed graph
steps, and MUST keep third-party analyzer chatter below warning level while preserving warnings and
errors.

#### Scenario: pyan and pyreverse receive canonical output format arguments

- GIVEN the architecture graph workflow reaches the pyan or pyreverse step
- WHEN it constructs the runtime namespace for that step
- THEN it MUST pass `output_format` rather than a legacy `format` field
- AND the recorded summary command MUST include the effective `--format` value

#### Scenario: graph-step exceptions still produce a summary artifact

- GIVEN an architecture graph step raises a supported execution or argument-shape exception
- WHEN the workflow records the failed step
- THEN it MUST append a failed step with `exit_code` and `error`
- AND it MUST write `var/reports/architecture/graph-summary.json`
- AND it MUST stop unless `--continue-on-error` is active

#### Scenario: pyan info logs do not flood CI output

- GIVEN repository logging is configured to show INFO records
- WHEN the pyan runtime invokes the third-party call-graph analyzer
- THEN pyan INFO and DEBUG analyzer records MUST be suppressed for that invocation
- AND pyan WARNING and ERROR records MUST remain visible

#### Scenario: changed-only skip is not the only graph-workflow proof

- GIVEN a change modifies architecture graph orchestration or graph-tool runtime behavior
- WHEN local validation runs before closeout
- THEN maintainers MUST run full architecture graph generation, not only changed-only skip evidence
- AND local CI emulation MAY supplement that proof by validating the hosted job envelope

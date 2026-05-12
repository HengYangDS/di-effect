# Design: Harden Architecture Graph CI

---

## Context

The architecture job is a diagnostic lane: it should reveal architecture drift and graph-tool
breakage before those failures reach remote CI. The failure that triggered this change was not in
the external tools themselves. It was an argument contract drift between the architecture graph
orchestrator and owned command runtimes. The orchestrator built `RuntimeNamespace(format=...)`,
while
the pyan and pyreverse command runtimes read `args.output_format`.

The workflow also wrote the summary only after a step returned normally. A raised exception stopped
the job before `var/reports/architecture/graph-summary.json` existed, so the hosted artifact warning
became a secondary symptom. Finally, pyan emitted large INFO-level analyzer traces under the repo
logging environment, making CI output harder to inspect.

---

## Goals / Non-Goals

**Goals:**

- Keep the orchestrator and owned tool runtimes on one argument-shape contract.
- Ensure graph-step failures produce structured summary artifacts.
- Preserve warnings while suppressing lower-level third-party analyzer noise.
- Use full local graph execution as proof for graph-workflow changes.

**Non-Goals:**

- Add a new architecture graph engine.
- Hide graph-tool warnings or errors.
- Depend on changed-only skip evidence for graph workflow correctness.

---

## Decisions

- Use `output_format` in the orchestrator for both pyan and pyreverse because that is the owned
  command-runtime contract.
- Include `--format` in the displayed summary command for pyan and pyreverse so hosted artifacts
  show the effective format choice.
- Catch only expected architecture step execution and shape exceptions
  (`RuntimeError`, `OSError`, `ValueError`, `KeyError`, `TypeError`, and `AttributeError`) and
  convert them into failed summary entries.
- Leave interruption and process-control exceptions uncaught.
- Raise pyan package loggers to at least `WARNING` only for the `create_callgraph` call, then
  restore
  their previous levels.
- Keep GitLab local emulation in the validation chain, but pair it with a full local graph command
  because uncommitted worktrees and changed-only CI emulation can legitimately skip graph execution.

---

## Risks / Trade-offs

- Structured exception handling can turn an argument-shape bug into a clean failed summary rather
  than a traceback. That is intentional for CI artifacts, and targeted tests now lock the known
  argument-shape contract.
- Suppressing pyan INFO logs reduces diagnostic volume, but warnings and errors remain visible.
- The local proof chain is slightly longer because full graph generation is required when the graph
  workflow changes.

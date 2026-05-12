# Proposal: Harden Architecture Graph CI

---

## Why

Hosted architecture CI exposed two coupled defects in the graph workflow. The orchestrator passed
legacy `format` fields into owned `pyan` and `pyreverse` command runtimes that read
`output_format`, so clean CI failed with `output_format` before producing the architecture summary
artifact. That missing summary then caused a secondary artifact warning for
`var/reports/architecture/`, hiding the real root cause behind a weaker CI symptom.

The local full graph run also showed that third-party pyan info logging can flood CI output with
thousands of analyzer lines. That is not a functional failure, but it weakens diagnostics and makes
warnings harder to see.

---

## What Changes

In scope:

- Pass canonical `output_format` runtime arguments from the architecture graph orchestrator to pyan
  and pyreverse.
- Record the displayed pyan and pyreverse `--format` choices in the graph summary command payload.
- Convert supported architecture-step runtime and argument-shape exceptions into structured failed
  summary entries so CI artifacts exist on failure.
- Suppress pyan info/debug analyzer logs while preserving pyan warnings and errors.
- Add regression tests for pyan/pyreverse argument shape, failure-summary emission, and pyan log
  filtering.
- Document the CI/architecture validation lesson in the feature-delivery skill reference.

Out of scope:

- Changing the branch publication model or remote CI project settings.
- Replacing the architecture graph toolchain.
- Treating changed-only skip evidence as a substitute for a full graph command when the graph
  workflow itself changes.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `architecture-modeling`: subject=architecture-graph-ci-diagnostics; reuse=extend; change=the
  architecture graph workflow must use canonical tool-runtime argument names, persist structured
  summaries for tool failures, and keep analyzer log noise below warning level while preserving
  actionable warnings

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/cli/architecture_graphs.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/pyan.py`
  - `tests/unit/di_effect_tooling/repo/architecture/cli/test_architecture_graphs.py`
  - `tests/unit/di_effect_tooling/repo/architecture/runtime/test_pyan.py`
  - `skills/di-effect-feature-delivery/references/feature_delivery_reference.md`

- Interfaces, migrations, or operational risks:

  - Existing public command names stay unchanged.
  - CI failure diagnostics become more structured because `graph-summary.json` is written even when
    a graph step raises a supported execution or argument-shape exception.
  - pyan warnings still flow to logs; only lower-level third-party analyzer chatter is filtered.

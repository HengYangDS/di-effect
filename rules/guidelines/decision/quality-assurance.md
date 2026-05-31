# Quality Assurance

Closeout gate for design, code, docs, and rules changes. Failed items block closeout unless the
variance is represented in governed policy data.

---

## Contract

| Field     | Resolution                                                                                                                             |
| --------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| Authority | [Development Guidelines](../../guidelines.md), [runbook registry](../../../docs/guides/reference/runbook-registry.md), and SSOT gates. |
| Trigger   | Merge, handoff, refactor closeout, rule-surface change, public API change, or proof claim.                                             |
| Action    | Prove each affected surface with the narrowest sufficient gate, then record evidence and unresolved risks explicitly.                  |
| Evidence  | Gate output, coverage/lint/type results, bundle/link checks for rules, and machine-followable evidence paths.                          |
| Stop      | Missing proof closure, policy variance outside governed data, recreated debt baselines, untested critical path, or stale docs.         |

---

## Closeout Gate

### Usage

Use this gate before merge, handoff, or refactor closeout. Fix failed items before claiming closure.

### Tool Selection

Use one blocking tool per semantic domain. A faster tool replaces an incumbent only when it
preserves the same contract, reduces the maintained surface, and has repository evidence for zero
unresolved diagnostic drift. Otherwise it stays advisory.

| Domain                    | Blocking selection                         | Replacement posture                                                                   |
| ------------------------- | ------------------------------------------ | ------------------------------------------------------------------------------------- |
| Python lint and format    | Ruff check and Ruff format                 | Keep. Do not reintroduce Black, isort, Flake8, or Pylint as parallel style owners.    |
| Python type contracts     | mypy                                       | Keep as SSOT until a faster checker proves equivalent on this repo. Use ty or Pyrefly |
|                           |                                            | only as canary lanes before promotion.                                                |
| Python docstring contract | pydoclint plus Ruff DOC rules              | Keep pydoclint for signature semantics. Treat docformatter as retireable local        |
|                           |                                            | cleanup once Ruff/pydoclint cover the required behavior.                              |
| Markdown format and lint  | mdformat plus markdownlint-cli2            | Keep unless dprint or Prettier proves byte-stable output and rule parity.             |
| TOML                      | Taplo                                      | Keep; evaluate Tombi only if schema diagnostics or maintenance justify migration.     |
| YAML, JSON, INI           | Existing tool-bound formatters and linters | Keep dedicated tools unless the format-selection policy proves a lower-entity stack.  |
| Prose style               | Vale                                       | Keep for repo-specific semantic rules; use Harper, textlint, or alex only as advice.  |
| Shell                     | shfmt plus ShellCheck                      | Keep.                                                                                 |
| Hook orchestration        | pre-commit                                 | Evaluate faster runners only as orchestration swaps; they must not change gate        |
|                           |                                            | semantics.                                                                            |

### Design

- [ ] The changed surface has one semantic owner.
- [ ] New abstractions have at least three real call sites or remove a current duplicated owner.
- [ ] Public APIs have explicit typing, Result/Effect contracts where applicable, and DI markers at
  boundaries.
- [ ] Compatibility behavior lives only in approved compatibility boundaries.
- [ ] Performance work has profiling evidence and a trigger.

### Architecture

- [ ] Data flow is documented in SSOT as at most five ordered steps or one diagram.
- [ ] A feature change touches no more than two semantic modules, or the same change includes a
  split/refactor plan.
- [ ] Module boundaries match
  [Module Split Strategy](context-rationale.md#module-split-strategy-cohesion-first).
- [ ] No package-root shim, alias shell, or forwarding layer remains as closure debt.

### Testing

- [ ] Unit tests are deterministic and do not require external services.
- [ ] Coverage is >= 95% line and >= 90% branch for business logic.
- [ ] Critical paths are 100% covered.
- [ ] Mocks/stubs are limited to external boundaries.
- [ ] Test names or docstrings state the behavior under test.

### Code Quality

- [ ] [RUN-95](../../../docs/guides/reference/runbook-registry.md#code-quality-local) layout check
  passes.
- [ ] CCN \<= 10 for touched functions.
- [ ] Library modules have no import-time side effects.
- [ ] Public APIs meet docstring requirements.
- [ ] Modules over the soft threshold are split or actively being split in the same change.

### Rule Surface

- [ ] New or changed rules name authority, trigger, action, evidence, and stop condition.
- [ ] Rule changes link to machine owners instead of copying their payloads.
- [ ] Deleted baselines/allowlists/exemptions are not recreated.
- [ ] Offline guideline bundle and guideline link checks are run when guideline content changes.

---

## Maturity Path

### Stages

1. Baseline: validate behavior quickly with concrete code and clear tests.
1. Robustness: split by semantic owner when duplication or coupling appears.
1. Scalability: add registries, manifests, and automated gates only when they remove real
   coordination or validation cost.

### Migration Trigger

Move to the next stage when current friction appears in gates, repeated manual fixes, or more than
two semantic owners for one concern.

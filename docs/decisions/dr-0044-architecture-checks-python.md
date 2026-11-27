---
subject: di-effect:decision:dr-0044
role: decision
state: canonical
relations:
  current_owner:
    - ../../.config/checks/import-linter/import-linter.toml
decision_id: DR-0044
decision_status: accepted
owner: architecture-committee
date: 2026-03-08
decision_changed: 2026-11-17
record_reviewed: 2026-11-15
---

# DR-0044: Python Architecture Checks

## Context

The repository needs architecture boundary checks that go beyond dependency declarations. A
manifest says what a package depends on. It does not say which imports the architecture allows
between the packages.

## Decision

Import Linter checks the import boundaries between the packages. The contracts are declared in
[`import-linter.toml`](../../.config/checks/import-linter/import-linter.toml). That file is the
authority, and this record keeps the ruling behind it.

The file declares three contracts:

- `product-layers` orders the nine packages in five layers. A package imports only from the layers
  below it, and packages in one layer do not import each other.
- `no-removed-distribution` forbids every package to import a distribution that the repository
  removed.
- `core-layers` orders five subpackages of the core as DR-0002 rules: `injector`, then `registry`
  and `scope` as one layer, then `computation`, `runtime.effect` and `result`. A subpackage that
  several layers use is in no layer.

The layers, from top to bottom:

| Layer | Packages                                                                                  |
| ----- | ----------------------------------------------------------------------------------------- |
| 1     | `di_effect_cli`, `di_effect_orchestration`                                                |
| 2     | `di_effect_data`                                                                          |
| 3     | `di_effect_adapters`, `di_effect_governance`, `di_effect_observability`, `di_effect_test` |
| 4     | `di_effect_stdlib`                                                                        |
| 5     | `di_effect_core`                                                                          |

The core is the lowest layer and imports none of the other packages. This keeps the boundary that
the record names: the core must not import extension packages.

pip-audit audits the locked requirements against the PyPI advisory database.

Both tools are development tools. The root manifest declares them in its `check` dependency group,
and no package depends on them. Each runs as a Nox session: `imports` for the contracts and `audit`
for the advisories.

## Alternatives Rejected

The record compared no other import checker. It says so in one sentence:

> No competing option was selected as the preferred decision.

Two alternatives without a tool remain on record:

- Dependency declarations alone. The context rejects them, because the boundaries need a check
  that declarations do not give.
- Manual architecture review. The record names it only as the state to return to when the tools
  are withdrawn, and it gives no reason against it.

## Consequences and Boundary

The contracts are enforced whenever the Nox session `imports` runs. A change that makes a package
import from a higher layer, or from another package of its own layer, fails that session.

The session `audit` fails on a known vulnerability in a locked requirement, unless
[`policy.toml`](../../.config/checks/pip-audit/policy.toml) declares an exception for it.

The boundary of the record:

- The contracts cover the nine packages. They do not check `tests/`, `examples/` or `tools/`.
- An import made only for type checking is outside the contracts, because the file sets
  `exclude_type_checking_imports`.
- The tools stay development tools: no package manifest declares them.

To withdraw the decision, remove the tools from the development dependencies and return to manual
architecture review.

## Evidence and Revisit

The kept owners of these facts are:

- The tool: [Import Linter](https://github.com/seddonym/import-linter).
- The contracts:
  [`.config/checks/import-linter/import-linter.toml`](../../.config/checks/import-linter/import-linter.toml).
- The sessions `imports` and `audit`: [`noxfile.py`](../../noxfile.py).
- The `check` dependency group: the root [`pyproject.toml`](../../pyproject.toml).
- The layering as a rule for contributors: [CONTRIBUTING.md](../../CONTRIBUTING.md).

The ruling changed three times after its last recorded amendment, and the table below now holds
the changes:

- The record also named a boundary for the compatibility package, which must not import the core.
  That contract left on 2026-05-22, when the package was removed.
- On 2026-11-14 the layering of all nine packages and the ban on removed distributions were
  declared, and the checks of the removed repository tooling left the ruling: Pyreverse diagrams,
  Grimp exports of the import graph, Pydeps and Pyan graphs, Bandit, docstr-coverage, and the rule
  that tools run through the commands of that tooling.
- On 2026-11-17 the contract `core-layers` was declared. A trial on a scratch clone kept it, and
  the same layers in reversed order broke.

Revisit if an accepted import boundary cannot be checked by the selected tool, or a
development-only analysis dependency enters production runtime.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Repository Steward took the decision. The record changed as
follows:

| Version | Date       | Class    | Change                                                              |
| ------- | ---------- | -------- | ------------------------------------------------------------------- |
| 1.4     | 2026-11-17 | Amended  | Declare the layers inside the core that DR-0002 rules               |
| 1.3     | 2026-11-14 | Amended  | Declare the five layers; withdraw the checks of the removed tooling |
| 1.2     | 2026-05-22 | Amended  | Withdraw the compatibility package's boundary with the package      |
| 1.1     | 2026-05-12 | Amended  | Normalize DEC metadata and command reference                        |
| 1.0     | 2026-03-22 | Accepted | Initial Python architecture checks record                           |

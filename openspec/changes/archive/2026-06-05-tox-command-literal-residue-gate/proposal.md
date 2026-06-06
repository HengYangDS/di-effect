# Proposal: tox-command-literal-residue-gate

---

## Why

`tox.ini` remains a live matrix projection consumed by the Docker-backed tox-matrix runtime, but
public guidance and governance text must not preserve bare tox commands as alternate executable
surfaces. The command-literals gate already rejects direct repo-module entrypoints in root
configuration and active guidance; it should also reject public bare tox command rows.

---

## What Changes

In scope:

- Add a command-literals policy marker for bare tox command invocations in governed guidance and
  root execution configuration.
- Keep the package-owned tox-matrix runtime free to invoke tox inside its Docker cell
  implementation.
- Remove the remaining archived bare tox command literal from the prior tox command-plane proposal.

Out of scope:

- Removing `tox.ini`.
- Changing tox envlist semantics.
- Replacing the Docker-backed tox-matrix implementation.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=tox-command-literal-residue-gate; reuse=extend;
  change=command-literals rejects public bare tox command invocations while preserving the
  package-owned runtime implementation; facet:lifecycle=validation; facet:surface=cli;
  facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/command_literals.toml`
  - `di-effect repo check policy command-literals`
  - `tests/unit/di_effect_tooling/repo/policy/checks/surfaces/test_command_literals.py`
  - `tests/unit/di_effect_tooling/repo/test_command_literals_policy.py`

- Interfaces, migrations, or operational risks:

  - Public guidance should use `di-effect test tox-matrix`; package runtime internals can continue
    to invoke tox inside Docker.

## MODIFIED Requirements

### Requirement: Hosted CI Bootstrap Uses Explicit Repository Wrapper And Python Contracts

Hosted CI and local CI emulation MUST resolve the repository `di-effect` wrapper and Python runtime
through explicit repository-owned contracts before running policy, pre-commit, test, or secret
scanning gates.

#### Scenario: precommit shellcheck uses repository-installed runtime

- GIVEN a hosted CI precommit job needs to run the ShellCheck hook
- WHEN the job bootstraps pre-commit tooling
- THEN ShellCheck MUST be installed through repository-owned CI bootstrap before the hook runs
- AND the ShellCheck pre-commit hook MUST execute the installed system `shellcheck` binary
- AND pre-commit MUST NOT build a `shellcheck_py` hook environment that downloads ShellCheck during
  hook installation

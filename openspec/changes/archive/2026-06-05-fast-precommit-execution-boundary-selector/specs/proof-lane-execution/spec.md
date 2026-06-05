# Delta for Proof Lane Execution

---

## MODIFIED Requirements

### Requirement: Pre-commit Uses a Safe File-Scoped Fast Path

The repository pre-commit hook MUST prefer explicit file-scoped execution only when staged files do
not overlap unstaged working-tree edits, MUST narrow autofix-only retries to the auto-fixed file
set, and MUST default ordinary local commit traffic to a tracked fast-lane config with
host-preferred execution while preserving the canonical full config and Docker fallback for heavy
enforcement. When that fast-lane config is selected, the hook MUST keep hook-applied modification
detection scoped to the resolved file set instead of probing the entire repository diff surface.

#### Scenario: No staged or unstaged overlap

- GIVEN a commit with staged files that have no overlapping unstaged edits
- WHEN `.githooks/pre-commit` selects its execution mode
- THEN it MUST invoke the file-scoped fast path
- AND the hook reports that the fast path was used
- AND the hook MUST select the tracked fast-lane config unless heavy enforcement is enabled
- AND it MUST prefer host execution when the local pre-commit toolchain is available

#### Scenario: Overlap forces staged-index fallback

- GIVEN staged files that also have unstaged working-tree edits
- WHEN the pre-commit hook evaluates the target set
- THEN it MUST fall back to staged-index execution
- AND changed-file manifest synchronization remains correct after autofixes

#### Scenario: Windows argv limit forces staged-index fallback

- GIVEN staged files with no unstaged overlap
- AND the file-scoped pre-commit command would exceed the Windows process argv limit
- WHEN `.githooks/pre-commit` selects its execution mode
- THEN it MUST fall back to staged-index execution
- AND the hook reports that file-scoped mode was unsafe for the platform

#### Scenario: Autofix-only retry narrows to modified files

- GIVEN a file-scoped pre-commit run fails only because hook fixers modified tracked files
- WHEN `.githooks/pre-commit` stages those files and retries the hook lane
- THEN it MUST rerun only the auto-fixed file subset
- AND it MUST preserve the broader original scope when any non-autofix failure is present

#### Scenario: Heavy enforcement selects the canonical full config

- GIVEN `DI_EFFECT_PRE_COMMIT_ENFORCE_HEAVY=1` or `DI_EFFECT_PRE_COMMIT_ENFORCE_DOC_HEAVY=1`
- WHEN [`.githooks/pre-commit`](../../../../../../.githooks/pre-commit) resolves the pre-commit
  config path
- THEN it MUST use [`.pre-commit-config.yaml`](../../../../../../.pre-commit-config.yaml)
- AND the fast-lane config MUST remain a default local optimization rather than a heavy-proof
  replacement

#### Scenario: Docker fallback remains available for fast-lane commits

- GIVEN the default fast lane is selected
- AND the operator forces Docker-backed execution or the host pre-commit toolchain is absent
- WHEN `.githooks/pre-commit` resolves its runtime path
- THEN it MUST fall back to Docker-backed execution
- AND the fast-lane config MUST still remain the selected proof surface unless heavy enforcement is
  enabled

#### Scenario: Fast-lane runner avoids repository-wide diff probes

- GIVEN [`.githooks/pre-commit`](../../../../../../.githooks/pre-commit) selects
  [`.pre-commit-fast.yaml`](../../../../../../.pre-commit-fast.yaml)
- AND the hook has a resolved changed-file manifest for the current scope
- WHEN it dispatches the fast-lane pre-commit runner
- THEN hook-applied modification detection MUST be limited to the resolved scope files
- AND the runner MUST continue using pre-commit-managed hook environments and file selectors
- AND the canonical full config MUST remain on stock pre-commit orchestration semantics

#### Scenario: fast-lane execution-boundary selector mirrors the full lane

- GIVEN `.pre-commit-fast.yaml` carries the default fast-lane `check-execution-boundary` hook
- AND `.pre-commit-config.yaml` carries the canonical full-lane `check-execution-boundary` hook
- WHEN either selector is maintained
- THEN the fast-lane selector MUST match the canonical full-lane selector
- AND the selector MUST include the current control-plane unattended git policy path rather than
  retired agent tooling paths

#### Scenario: hosted CI retains shared proof-lane entry tokens

- GIVEN hosted GitHub and GitLab CI surfaces project the repository proof lanes
- AND `.config/tooling/repo/ci_template_consistency.toml` declares shared required CI tokens
- WHEN hosted CI templates or generated workflow files are maintained
- THEN CI runtime policy MUST fail when a shared hosted CI token is missing from any governed hosted
  surface
- AND the shared token set MUST include the fast pre-commit config invocation and policy profile
  invocation surfaces

#### Scenario: local justfile mypy recipes retain canonical non-daemon invocation

- GIVEN local justfile quality recipes provide `lint` and `type-check` proof lanes
- AND canonical pre-commit and policy mypy entrypoints use non-daemon mypy execution
- WHEN local quality recipes are maintained
- THEN each mypy quality recipe MUST invoke `di-effect repo check quality mypy --no-daemon`
- AND local proof-lane reproduction MUST NOT rely on target-count daemon-selection heuristics

#### Scenario: pre-commit Ruff hooks retain dev-requirement pin parity

- GIVEN root dev requirements define the canonical Ruff executable version pin
- AND `.pre-commit-config.yaml` and `.pre-commit-fast.yaml` both invoke `ruff-pre-commit`
- WHEN Ruff versions are maintained
- THEN each Ruff pre-commit hook repository revision MUST match the canonical Ruff executable pin
- AND the full and fast pre-commit lanes MUST NOT carry independent Ruff hook revision drift

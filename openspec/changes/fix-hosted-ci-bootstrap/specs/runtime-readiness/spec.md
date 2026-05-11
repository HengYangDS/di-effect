# Delta for runtime-readiness

---

## ADDED Requirements

### Requirement: Hosted CI Bootstrap Uses Explicit Repository Wrapper And Python Contracts

Hosted CI and local CI emulation MUST resolve the repository `di-effect` wrapper and Python runtime
through explicit repository-owned contracts before running policy, pre-commit, test, or secret
scanning gates.

#### Scenario: clean hosted GitLab container resolves the wrapper

- GIVEN a GitLab CI job starts from a clean Python container image
- WHEN the job runs a repository gate through `di-effect`
- THEN the job MUST have a repository-local `di-effect` command on `PATH`
- AND `DI_EFFECT_REPO_ROOT` MUST point at the checked-out project directory
- AND `DI_EFFECT_PYTHON` MUST intentionally resolve to the container Python interpreter

#### Scenario: local host override cannot silently use system Python

- GIVEN an operator runs the root `di-effect` wrapper outside hosted CI
- AND `DI_EFFECT_PYTHON` is set to a system interpreter such as `python3`
- WHEN the wrapper evaluates the runtime
- THEN it MUST fail with a clear canonical pixi host-env message
- AND it MUST NOT execute repository command-plane code under that system interpreter

#### Scenario: GitLab local fast scope remains host-authored

- GIVEN `di-effect ci gitlab-local` starts a fast local GitLab emulation run
- AND the copied container workspace creates a synthetic baseline commit
- WHEN fast policy and changed-test stages resolve changed scope
- THEN they MUST consume the host materialized governance-facts manifest explicitly
- AND they MUST NOT replace that manifest with an empty container working-tree diff

#### Scenario: MCP-sensitive GitLab local scope prepares evidence before policy

- GIVEN `di-effect ci gitlab-local` starts a fast local GitLab emulation run
- AND the host-authored governance-facts manifest includes MCP-sensitive changed paths
- WHEN the local GitLab job reaches its pre-policy bootstrap
- THEN it MUST run repo-local MCP smoke before `di-effect ci pipeline --mode fast`
- AND the policy stage MUST see fresh MCP service evidence from the emulated container workspace

#### Scenario: GitLab local refuses untracked working-tree inputs

- GIVEN `di-effect ci gitlab-local` starts a non-dry-run local GitLab emulation run
- AND the working tree contains untracked files
- WHEN the local emulator wrapper performs preflight
- THEN it MUST fail before starting the container job
- AND it MUST explain that gitlab-ci-local container materialization excludes untracked files

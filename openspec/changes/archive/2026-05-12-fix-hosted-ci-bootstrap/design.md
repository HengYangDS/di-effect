# Design: Fix Hosted CI Bootstrap

---

## Context

The repository wrapper is the command-plane entrypoint. Hosted CI runs in clean Python containers
that do not inherit local shell `PATH` or pixi state, while local developer validation must use the
canonical pixi host environment. GitLab local emulation copies the repository into a container and
creates a synthetic baseline, so working-tree diff discovery inside that container can report no
changed files unless host scope is frontloaded. GitHub `act` local emulation has the same copied
workspace boundary and also requires explicit command-plane, dependency, governance-facts, and git
baseline bootstrap before repository gates run.

---

## Goals / Non-Goals

**Goals:**

- Make hosted GitLab jobs resolve `di-effect` before any policy, pre-commit, or gitleaks step.
- Make local host invocations reject accidental system Python overrides.
- Make GitLab local fast policy and changed-test stages consume the host governance-facts scope
  explicitly.
- Make GitHub `act` local fast runs consume the same host governance-facts scope and recreate a
  usable git baseline in copied workspaces.
- Make hosted CI, GitLab local emulation, and GitHub `act` fast emulation prepare MCP service
  evidence before policy when the changed scope touches MCP-sensitive surfaces.
- Keep RepoOS ontology checks compatible with fresh CI checkouts where ignored `var/` state is
  absent.

**Non-Goals:**

- Change remote publication rules or task-branch lifecycle policy.
- Introduce another CI workflow dialect.
- Promote ignored runtime state to tracked repository truth.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Active change folders under `openspec/changes/`
  - Delta specs under `openspec/changes/<slug>/specs/<capability>/spec.md`

- Repo-local extensions retained:

  - `di-effect ci gitlab-local` as a repository-owned local emulator wrapper.

- Repo policy checks for changed-scope, generated projection, and OpenSpec deltas.
- Local GitHub `act` workflows as repository-owned emulator templates.
- Rejected parallel workflow:

  - A separate local-only CI script was rejected because it would leave the hosted GitLab bootstrap
    and local proof path divergent.

---

## Decisions

- Bootstrap hosted GitLab jobs by creating `var/tmp/ci/bin/di-effect`, prepending it to `PATH`, and
  setting `DI_EFFECT_PYTHON=python` inside CI containers.
- Guard the root wrapper so local `DI_EFFECT_PYTHON` overrides must target `.pixi/envs/di-effect`
  unless hosted CI or an explicit break-glass flag is present.
- Materialize governance facts on the host before GitLab local execution, pass the payload into the
  container, and pass the resulting manifest explicitly to fast policy and changed-test commands.
- Materialize governance facts on the host before GitHub `act` execution, pass canonical bindings
  payload JSON, and required MCP services through `act --env`, and write the manifest inside the
  copied workspace before running `di-effect ci pipeline --mode fast`.
- Initialize a synthetic git baseline in local `act` copied workspaces so pre-commit and repo gates
  can use git-backed file queries without masking the host-authored changed scope.
- Use the repo-local `workspace mcp smoke` command for hosted and emulated MCP-sensitive diffs,
  avoiding Docker-only OpenSpec smoke in slim hosted runners and producing service evidence before
  policy gates inspect it.
- Treat default RepoOS JSON under `var/artifacts` as ignored runtime state for check mode; generated
  tracked markdown remains the checkable projection.

---

## Risks / Trade-offs

- Real changed-scope emulation can run more gates locally than the previous empty-scope behavior;
  this is intentional because it mirrors remote CI failure modes.
- Passing governance facts through job variables adds payload size, but the payload is bounded by
  the changed-scope surface and avoids relying on copied `.git` state.
- Local `act` workflows install the locked dev dependency set before invoking `di-effect`; this adds
  startup cost but makes the emulator fail on the same dependency bootstrap class as hosted GitHub
  Actions.

---

## Migration Plan

- Keep existing hosted CI job names and stages.
- Regenerate `.gitlab-ci.yml` from the GitLab template.
- Validate with targeted unit tests, template sync, GitLab local `ci_fast`, and GitHub `act`
  `ci-fast`.

---

## Open Questions

- None.

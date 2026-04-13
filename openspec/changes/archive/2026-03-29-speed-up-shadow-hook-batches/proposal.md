# Proposal: Speed up shadow hook batches

______________________________________________________________________

## Why

Docker-backed hook lanes already avoid the slow bind-mounted worktree by materializing a
container-local shadow repo, but the current runtime still repeats two avoidable costs:

- eligible serial hook steps re-materialize the same read-only snapshot even when they run
  back-to-back against the same repo state
- every shadow materialization pays separate tracked and untracked `git ls-files` probes
  before building the tar stream

On Windows-backed Docker runtimes, those costs dominate the wall time much more than the
repo-local checks themselves. The proof lane needs the same coverage with less repeated
snapshot work.

______________________________________________________________________

## What Changes

In scope:

- let `.githooks/pre-push` reuse one prepared shadow root across consecutive serial
  read-only Docker-backed steps that explicitly opt into shared reuse
- keep the entrypoint thin by moving the reuse orchestration into
  `.githooks/_pre_push_execution.py`
- collapse duplicate tracked and untracked snapshot probes in
  `scripts.run.run_docker_shadow_exec`
- collapse shadow worktree sync-back delta discovery from three git probes into one
  porcelain-status probe
- add regression tests for serial shadow reuse and the combined snapshot path probe

Out of scope:

- reusing shadow roots for `pre-commit` autofix flows that sync back to the host worktree
- weakening proof coverage, changing hook step ordering, or changing host-safe routing
- introducing a persistent cross-invocation shadow cache

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=read-only hook serial batches may reuse one prepared
  shadow root segment and shadow snapshot discovery may avoid duplicate `git ls-files`
  probes while sync-back delta discovery may reuse one porcelain-status probe without
  reducing proof scope; facet:lifecycle=validation,runtime;
  facet:surface=cli; facet:execution=host,container; facet:consumer=human,agent;
  facet:authority=repo-local

______________________________________________________________________

## Impact

- Affected code/tests:

  - `.githooks/_pre_push_execution.py`
  - `.githooks/pre-push`
  - `scripts/run/run_docker_shadow_exec.py`
  - `tests/unit/scripts/test_pre_push_hook.py`
  - `tests/unit/scripts/test_run_docker_shadow_exec.py`
  - `openspec/changes/speed-up-shadow-hook-batches/`

- Interfaces, migrations, or operational risks:

  - Serial shadow reuse remains opt-in through `shared_shadow_safe` and stays limited to
    Docker-backed read-only steps.
  - `pre-commit` keeps its current `sync_back='worktree'` behavior because that path has
    different correctness constraints.

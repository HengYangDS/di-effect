# Design: Drop Windows Support And Keep Each Remote Independent

## Context

The proposal states the owner's two rules of 2026-11-25 and what they touch here. This design records the
decisions that the rules leave to this repository: what replaces each Windows branch, how the lock is limited,
which Linux job runs, how the macOS label is declared, and how the remote modes are checked.

## Goals / Non-Goals

**Goals:** no supported surface, test, lock entry or CI job names Windows; the macOS job is one model with one
label on both forges; this repository is shown to hold with no remote reached and with GitLab alone.

**Non-Goals:** qualifying another platform; rewriting history; the GitHub-alone and two-remote modes, which
belong to the repository that has a `github` peer.

## Decisions

- **Remove the Windows branches, keep the functions.** The three branches are never taken on macOS or Linux,
  so removing them changes nothing there. The `%` token of `expand_env_var` is the one remnant that does act
  there: it makes a depth-zero expansion raise on any string with a percent sign; removing it is the only
  change of behaviour on macOS and Linux. `di_effect_stdlib.io.windows_paths` is public, so its removal is
  breaking and the changelog lists it. Compared: keeping the branches as dead code, which leaves code that no
  proof exercises and that the rules no longer ask for. Chosen: remove; each caller passes its path through
  unchanged.
- **Limit uv with its own `environments` setting.** `[tool.uv] environments` lists `sys_platform == 'darwin'`
  and `sys_platform == 'linux'`; uv then resolves and locks for those alone. The relock of this Change
  removes five packages used only on Windows or in a browser and moves no version. Compared: a marker on each
  dependency, which repeats one fact in many places; leaving the lock universal, which keeps resolving for a
  platform that is not supported. Chosen: the setting, relocked in the same commit.
- **One Linux job: arm64 Linux on GitHub.** The rules allow Linux where a need is shown. The kit's orchestrator
  extras (`apache-airflow`, `dagster` and others) make it a library that runs inside orchestrator workers, and
  such workers commonly run on Linux servers, so Linux is a target. Of the Linux jobs the rules allow, only arm
  Linux may run on both forges, so only an arm Linux job can be mirrored, as the rules ask of work that both
  forges run. GitHub hosts arm64 Linux runners (`ubuntu-24.04-arm`), and the toolchain is already locked for
  `linux-arm64`. Compared: x86 Linux on GitHub (`ubuntu-latest`, the job until now), which GitLab may never
  mirror; no Linux job, which leaves a target unproved everywhere; arm Linux on both forges now, which brings
  back the GitLab arm Linux job that this repository's pipeline dropped on 2026-11-21 and adds a job on the
  shared guests to every push. Chosen: `ubuntu-24.04-arm` in the GitHub runners and no Linux job on GitLab for
  now; a GitLab arm Linux job, when one is added, mirrors this one. Consequence: since GitHub is not a peer
  here, no proof in this repository runs on Linux; the changelog says so.
- **One macOS label, declared in the verification model.** `.config/ci/verification.toml` names
  `["macos-latest", "review"]` and `["macos-latest", "protected"]` for GitLab, as `macos-latest` is already
  named for GitHub, and `ethos lane project` writes both forge files from that one model. Whether one
  declaration can serve both forges is ETHOS's schema to say; until it does, each forge's table names the same
  label.
- **Remote modes as acceptance.** Local only: in the lane, with its GitLab remote made unreachable for those
  commands alone (a per-command Git configuration override, so the configuration that every worktree shares is
  untouched), `ethos status` and the land preview pass. A clone without a remote cannot stand for this mode:
  ETHOS has not adopted it, so its status reports the missing lease, hooks and signing instead. GitLab alone:
  the review branch that carries this Change is published and its pipeline passes on the new labels. The other
  two modes need a `github` peer.
- **Supersession.** The ruling of `tooling-core-runtime-convergence` that keeps the three Windows branches for
  a later qualification, and the intent of native qualification on Windows that it sets aside, are superseded
  by this Change. That Change's design is not edited: ETHOS admits one Change per commit, and its design keeps
  what was decided when it was decided.

## Risks / Trade-offs

- A caller on Windows, or one that imports the removed names, breaks at 0.5.0 → the changelog names every
  removed name and states that Windows is not supported.
- The first push needs the new runner tags → the administrator of the shared GitLab runners adds them; the
  lane is not pushed before they are read on the runners.
- Linux stays unproved in this repository → the changelog names only the platforms the proof ran on; the
  public repository's GitHub job is where Linux runs.

## Migration Plan

One commit carries the code, the tests, the lock and the CI model. Its landing needs the whole proof, and
its archive needs one review of the whole change by a reviewer that has not seen it, with every finding
answered in code or in this design. Rollback is a later commit that restores them; history is not
rewritten.

## Open Questions

None.

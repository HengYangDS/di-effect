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
  so removing them changes nothing there. Three remnants do act there: the `%` token of `expand_env_var`,
  which makes a depth-zero expansion raise on any string with a percent sign, and the backslash rewrites of
  the path-scan glob patterns and of the resolver's relative resource paths, which keep a backslash from ever
  being taken literally. Removing them changes behaviour on macOS and Linux; removing the rewrites is
  breaking for a caller that wrote a backslash for a slash, and the changelog says so.
  `di_effect_stdlib.io.windows_paths` is public, so its removal is breaking and the changelog lists it.
  Compared: keeping the branches as dead code, which leaves code that no proof exercises and that the rules
  no longer ask for; keeping the rewrites as normalization of portable identifiers, which serves only input
  written for Windows. Chosen: remove; each caller passes its path through unchanged.
- **One path resolver.** Without its Windows branch, the core's `resolve_fingerprint_path` is the stdlib's
  `safe_resolve`: resolve, and return the input when resolution fails. One function stays, in the core, since
  the stdlib may import the core and not the reverse, in `runtime.fingerprints.filesystem_paths`, the core's
  one module of filesystem paths (`normalize.path` declares no IO); it takes the generic name `safe_resolve`,
  and the stdlib's path helpers import it. The stdlib's own `safe_resolve` leaves, as a removed name.
  Compared: two copies, which let a later fix reach one and miss the other.
- **Limit uv with its own `environments` setting.** `[tool.uv] environments` lists the three platforms that
  the toolchain lock covers: arm64 macOS, arm64 Linux and x86-64 Linux. uv resolves for those alone and drops
  the wheels of other platforms; wheels whose tag uv maps to no environment, the browser and iOS wheels of a
  few kept packages, stay in the lock and are never installed. The relocks of this Change remove five packages used
  only on Windows or in a browser and move no version. Compared: a marker on each dependency, which repeats
  one fact in many places; leaving the lock universal, which keeps resolving for a platform that is not
  supported; `sys_platform` alone, which admits x86-64 macOS that the toolchain lock and the CI do not cover.
  Chosen: the setting, relocked with it. The list of platforms is carried by three tools, each in its own
  form: uv's `environments`, the platforms of the mise lock and the runners of the CI model. No declaration
  feeds all three today; one in ETHOS, from which each is derived, is where that would join, and it is common
  to every repository ETHOS governs.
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
  here, no proof in this repository runs on Linux; the changelog names the platforms that the proof ran on.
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
  by this Change. ETHOS admits one Change per commit, so that Change's design gains, in a commit of its own
  after this archive, one line that names this Change as superseding the ruling; otherwise it keeps what was
  decided when it was decided.

## Risks / Trade-offs

- A caller on Windows, or one that imports the removed names, breaks at 0.5.0 → the changelog names every
  removed name and states that Windows is not supported.
- The first push needs the new runner tags → the administrator of the shared GitLab runners adds them; the
  lane is not pushed before they are read on the runners.
- Linux stays unproved in this repository → the changelog names only the platforms the proof ran on; the
  public repository's GitHub job is where Linux runs.

## Migration Plan

One commit carries the code, the tests, the lock and the CI model, and its landing needs the whole proof.
The archive needs one review of the whole change by a reviewer that has not seen it; a second commit answers
every finding in code or in this design, and the archive's proof covers it. The forward pointer in the
design of `tooling-core-runtime-convergence` is a commit of that Change. Rollback is a later commit that
restores them; history is not rewritten.

## Open Questions

None.

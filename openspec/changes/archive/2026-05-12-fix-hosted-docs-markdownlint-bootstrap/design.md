# Design: Fix Hosted Docs Markdownlint Bootstrap

---

## Decision

Build markdownlint commands through the shared npx command-discovery helper, with local executable
preference and a tracked npx fallback.

---

## Rationale

The hosted failure came from assuming `markdownlint-cli2` exists on `PATH` in a clean CI runner.
That assumption is brittle because the docs job bootstraps Node.js and browser dependencies but does
not install a global markdownlint executable.

The repository already has an npx command-discovery helper used by other external tool surfaces.
Reusing that helper keeps executable lookup, fallback behavior, and install-hint diagnostics in one
place. The helper now exposes overloads that distinguish required command resolution from optional
probing, so callers that request `required=True` do not carry a false `None` type through command
builders.

The local hosted GitLab emulator can materialize linked worktrees as copied checkouts with a `.git`
file that points at the host's primary gitdir. That pointer is not necessarily available inside the
container, so any changed-path gate that uses `git diff | grep ... || true` can convert a git
metadata failure into a false "nothing changed" pass. Hosted CI templates now repair that copied
linked-worktree metadata into a synthetic local baseline for emulator runs and make changed-path
filters fail closed: unknown scope runs the broader proof lane.

The synthetic baseline is not a source of truth for changed-only docs checks. When
`di-effect ci gitlab-local` has already materialized governance facts on the host, the hosted docs
job consumes that frontloaded scope before it attempts in-container git diff discovery. This keeps
the emulator aligned with the task worktree's real changed scope while still failing closed if the
scope binding is missing or unreadable.

Warnings are handled as bootstrap drift, not cosmetic output. GitLab CI now initializes and re-owns
pip/uv cache directories before the first pip invocation, removes the deprecated pip
python-version-warning environment flag, and sets uv link mode to `copy` so container filesystem
topology does not produce cache or hardlink fallback warnings that obscure the real failure.
Optional docs link probes also use quiet executable discovery: a missing `lychee` binary emits only
the explicit skipped-check line for non-mandatory link checks, not a required-tool error report.

---

## Rejected Alternatives

- Install `markdownlint-cli2` globally in the hosted docs job. This would fix one job while leaving
  command construction dependent on ambient runner state.
- Special-case `npx` directly in the markdownlint runtime. This would duplicate command-discovery
  logic and leave other npx-backed surfaces with a weaker contract.
- Ignore the artifact upload warning. The warning was secondary, but initializing docs artifacts
  keeps future hosted failures focused on the real command or content error.
- Keep `git diff | grep ... || true` because hosted clones have valid git metadata. Rejected because
  the local emulator is specifically meant to frontload hosted failures from task worktrees;
  warnings that indicate broken scope authority are proof drift, not cosmetic noise.

---

## Validation Strategy

- Unit-test markdownlint command construction for both local executable preference and tracked npx
  fallback.
- Unit-test required and optional shared npx command resolution.
- Unit-test hosted CI template invariants for linked-worktree repair, declared cache initialization,
  frontloaded governance-facts docs scope, warning-hardening bootstrap, and fail-closed changed-path
  filters.
- Run the rendered hosted GitLab docs job locally with
  `di-effect ci gitlab-local --pipeline-file .gitlab-ci.yml --job docs`.
- Run the local GitLab fast job and GitHub `act` fast job before closeout.

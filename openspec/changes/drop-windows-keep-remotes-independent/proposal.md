# Proposal: Drop Windows Support And Keep Each Remote Independent

## Why

On 2026-11-25 the repository owner set two rules for every repository that ETHOS governs. Windows support
leaves each of them, its CI included: GitLab runs arm macOS and, where a need is shown, arm Linux; GitHub runs
arm macOS and, where a need is shown, arm Linux and x86 Linux; a repository that supports macOS alone runs arm
macOS alone. And each repository holds with no remote, with one and with two: local first, each remote
independent of the other, and where two remotes run the same work, the two are mirrors of each other. The same
day the owner chose `macos-latest` as the macOS runner label on both forges, GitLab adding `review` or
`protected`, and left this repository's way of meeting the rules to the agent that carries out its work.

What the rules touch in this repository, read at `d0b63c53e`:

- **CI**: no job runs on Windows. GitLab's macOS jobs ask for the runner tags `ci-macos-arm64-review` and
  `ci-macos-arm64-shell` (`.config/ci/verification.toml`), not the chosen label. The generated GitHub workflow
  runs `macos-latest` and `ubuntu-latest`; GitHub is not a peer of this repository, so that workflow does not run
  here.
- **Lock**: `uv.lock` resolves for every platform, Windows and the browser included.
- **Code**: the module `di_effect_stdlib.io.windows_paths` (`normalize_windows_long_path`,
  `WINDOWS_LONG_PATH_THRESHOLD`), called by the stdlib text and path-scan functions; a Windows branch in
  `di_effect_core.runtime.fingerprints.filesystem_paths.resolve_fingerprint_path`; a Windows hint in
  `di_effect_stdlib.config.env.require_env`. On macOS and Linux none of the three branches is taken:
  `normalize_windows_long_path` returns its input, `resolve_fingerprint_path` returns the resolved path, and the
  hint reads `export`. `di_effect_core.config.env.expand_env_var` also counts `%`, the token of Windows variable
  syntax, as unexpanded, so at depth zero it raises on a string such as `50%` on every system. The glob patterns
  of `di_effect_stdlib.io.path_scan` and the relative paths of `di_effect_stdlib.resources.resolver` rewrite a
  backslash to a slash on every system, so on macOS and Linux a backslash in them is never taken literally.
- **Tests**: the long-path case in `test_io_text.py`, three `os.name` branches in `test_system_config.py`, a
  `win32` threshold in `test_threading_concurrent.py`, a separator rewrite in the file URI test of
  `test_resources.py`, and the tests that pin the two backslash rewrites.
- **Current documents**: the platforms note of the unreleased changelog entry, which claims Linux and macOS
  although no proof of this tree has run on Linux since the arm Linux runner left this repository's GitLab
  pipeline; the baseline of the benchmarks README, taken on Windows; the sentence of DR-0002 that names the
  CI runners `ubuntu-latest` and `macos-latest`; and, in the design of the Change
  `tooling-core-runtime-convergence`, the ruling that keeps the three Windows branches for a later qualification
  and the intent of native qualification on Windows that it sets aside.
- **Toolchain**: neither the ETHOS pin nor `mise.lock` names a Windows platform.
- **Remotes**: one peer, GitLab, which is one of the valid modes. ETHOS has no check yet that shows a repository
  holding with no peer, one or two; until its peer-independence design takes this over, each repository's own
  Change states its modes and checks them.

## What Changes

- **BREAKING** `di_effect_stdlib.io.windows_paths` is removed with `normalize_windows_long_path` and
  `WINDOWS_LONG_PATH_THRESHOLD`; an import of them fails on every system. On Windows the stdlib text and
  path-scan functions and the fingerprint path resolver no longer convert long paths, and the hint of
  `require_env` no longer says `set`. The path-scan glob patterns and the resolver's relative resource paths
  take a backslash literally.
- `expand_env_var` no longer counts `%` as an expansion token, so at depth zero it returns a string such as
  `50%` instead of raising; an input that raised now returns, so no caller has to change.
- **BREAKING** With its Windows branch gone, the core's `resolve_fingerprint_path` equals the stdlib's
  `safe_resolve`: one function stays, the core's, renamed `safe_resolve`, and the stdlib's path helpers import
  it; the stdlib's own `safe_resolve` leaves, so import the core's. Every other function keeps its signature.
- uv resolves for arm64 macOS and arm64 and x86-64 Linux alone, the platforms that the toolchain lock covers,
  through its own `environments` setting, relocked with no package version moving.
- GitLab's macOS jobs ask for `macos-latest` with `review` or `protected`, so the macOS job carries the same
  label on both forges.
- Linux has one job, arm64 Linux on GitHub, in place of x86 Linux; no Linux job runs on GitLab yet. The design
  gives the need and the alternatives.
- The tests lose their Windows branches. The unreleased changelog entry lists the removed names, states that
  Windows is not supported and names the platforms that the proof ran on. The benchmarks README drops its
  Windows baseline, and DR-0002 names the CI runners by the model that declares them. This Change supersedes
  the ruling of `tooling-core-runtime-convergence` on the three Windows branches and the intent that it set
  aside.
- Remote modes: local only, with no remote reached, and GitLab alone are checked in this Change.

Out of scope: history, which is not rewritten (archived Changes, past release notes and past changelog
entries keep what they say, and so do the measurement host named in DR-0029 and the platforms that DolphinDB
itself names in the ecosystem study); GitHub alone and both remotes, which need a `github` peer that this
repository does not have and belong to the public repository that `public-publication` would form; a platform
other than macOS and Linux; the form of the ETHOS pin.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None: no spec states an operating system, so `skip_specs: true` applies.

## Impact

- A caller that imports the removed names, a caller that writes a backslash for a slash in a glob pattern or
  a resource path, and any caller on Windows, is affected from the release that carries this Change, planned
  as 0.5.0; its changelog says so.
- The two GitLab macOS runners must carry `macos-latest` with `review` and `protected` before this Change's
  first push; the administrator of the shared GitLab runners adds them.
- One Change touches code, tests, the lock and CI, so it has one independent review before its archive.
- Owner: the repository owner, who ruled on 2026-11-25 that the agent carrying out this repository's work
  admits this Change; the agent carries it out.

## 1. Remove the Windows code

- [x] 1.1 Remove `di_effect_stdlib.io.windows_paths` and its calls in `di_effect_stdlib.io.text` and
      `di_effect_stdlib.io.path_scan`; done when no code, test or document names the module or its two names,
      apart from history, this Change and the changelog's removal entry, and the stdlib IO tests pass.
      Done 2026-11-28: `git grep` finds them only in this Change and the changelog's removal entry; the
      stdlib unit tests pass.
- [x] 1.2 Remove the Windows branch of `resolve_fingerprint_path`; done when the function returns the resolved
      path on every system and the fingerprint tests pass.
      Done 2026-11-28: `test_runtime_fingerprint.py` passes.
- [x] 1.3 Make the hint of `require_env` read `export` alone; done when the stdlib config tests pass.
      Done 2026-11-28: `test_system_config.py` passes.
- [x] 1.4 Remove the Windows branches of `test_io_text.py`, `test_system_config.py` and
      `test_threading_concurrent.py`, and the separator rewrite of the file URI test in `test_resources.py`;
      done when those modules pass with their assertions unconditional.
      Done 2026-11-28: the four modules pass.
- [x] 1.5 Stop counting `%` as an expansion token in `expand_env_var`; done when
      `expand_env_var("50%", max_depth=0)` returns its input and the env tests pass.
      Done 2026-11-28: `test_env.py` passes.
- [x] 1.6 Take a backslash literally in the path-scan glob patterns and the resolver's relative resource paths;
      done when no package rewrites a backslash to a slash and the tests that pinned the rewrites assert the
      literal form.
      Done 2026-11-28: `git grep` finds no such rewrite under `packages/`; `test_io_path_scan.py` and
      `test_resources.py` pass.
- [x] 1.7 Keep one path resolver: the core's, renamed `safe_resolve`, imported by the stdlib's path helpers;
      done when the stdlib defines no resolver of its own and the fingerprint tests cover both the resolved
      path and the fallback.
      Done 2026-11-28: `test_runtime_fingerprint.py` and `test_text_paths.py` pass.

## 2. Limit the lock and the CI model

- [x] 2.1 Add `environments` for the platforms of the toolchain lock (arm64 macOS, arm64 and x86-64 Linux) to
      `[tool.uv]` and relock; done when `uv lock --check` passes, the lock names no Windows wheel or marker
      and no package version moves.
      Done 2026-11-28: `uv lock --check` passes; five packages left the lock, none moved; the browser wheels
      of kept packages stay.
- [x] 2.2 Name `macos-latest` with `review` and `protected` for GitLab and `ubuntu-24.04-arm` for GitHub's Linux
      job in `.config/ci/verification.toml`, and project the forge files; done when `ethos lane project --check`
      answers conforming.
      Done 2026-11-28: conforming; the GitLab tags and the GitHub Linux runner changed.

## 3. Correct the current documents

- [x] 3.1 In the unreleased changelog entry, list the removed names under the module-path removals and restate
      the platforms note: macOS proved, Linux locked and given a GitHub job, Windows dropped; done when
      the entry names no platform that the proof did not run on as proved.
      Done 2026-11-28.
- [x] 3.2 Drop the Windows baseline from `tests/benchmarks/README.md`; done when the README names no Windows
      result.
      Done 2026-11-28; its sample row is marked as an example.
- [x] 3.3 Make DR-0002 name the CI runners by the model that declares them; done when the record names no
      runner label.
      Done 2026-11-28.

## 4. Check the remote modes

- [x] 4.1 Local only: in the lane, with its GitLab remote made unreachable by a per-command Git configuration
      override, run `ethos status` and the land preview; done when both answer pass.
      Done 2026-11-28: under the override, and with HTTP made unreachable as well, `ethos status` answered
      pass ready and the land preview pass ready_to_land.
- [x] 4.2 GitLab alone: the review branch that carries the commit to be landed is published and its pipeline
      passes on the new labels; done when that pipeline passes.
      Done 2026-11-28: the review pipeline passed on `macos-latest` with `review`.

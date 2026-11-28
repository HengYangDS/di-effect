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
      `test_threading_concurrent.py`; done when those modules pass with their assertions unconditional.
      Done 2026-11-28: the three modules pass.
- [x] 1.5 Stop counting `%` as an expansion token in `expand_env_var`; done when
      `expand_env_var("50%", max_depth=0)` returns its input and the env tests pass.
      Done 2026-11-28: `test_env.py` passes.

## 2. Limit the lock and the CI model

- [x] 2.1 Add `environments` for macOS and Linux to `[tool.uv]` and relock; done when `uv lock --check`
      passes, the lock names no Windows wheel or marker and no package version moves.
      Done 2026-11-28: `uv lock --check` passes; five packages left the lock, none moved; the browser wheels
      of kept packages stay.
- [x] 2.2 Name `macos-latest` with `review` and `protected` for GitLab and `ubuntu-24.04-arm` for GitHub's Linux
      job in `.config/ci/verification.toml`, and project the forge files; done when `ethos lane project --check`
      answers conforming.
      Done 2026-11-28: conforming; the GitLab tags and the GitHub Linux runner changed.
- [x] 2.3 Read that the two GitLab macOS runners carry the new tags; done when the administrator of the shared
      GitLab runners confirms them, before the first push.
      Done 2026-11-28: confirmed from each runner's detail view; the old tags stay until `main` is
      published on the new ones.

## 3. Correct the current documents

- [x] 3.1 In the unreleased changelog entry, list the removed names under the module-path removals and restate
      the platforms note: macOS proved, Linux locked and given a GitHub job, Windows dropped; done when
      the entry names no platform that the proof did not run on as proved.
      Done 2026-11-28.
- [x] 3.2 Drop the Windows baseline from `tests/benchmarks/README.md`; done when the README names no Windows
      result.
      Done 2026-11-28.

## 4. Check the remote modes

- [ ] 4.1 Local only: in the lane, with its GitLab remote made unreachable by a per-command Git configuration
      override, run `ethos status` and the land preview; done when both answer pass.
- [ ] 4.2 GitLab alone: the review branch that carries the commit to be landed is published and its pipeline
      passes on the new labels; done when that pipeline passes.

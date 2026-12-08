# Tasks

## 1. State the range in the carriers that run

- [ ] 1.1 Change `requires-python` to `>=3.14,<3.15` in the root manifest and the nine package
      manifests; done when `git grep -c 'requires-python = ">=3.14,<3.15"'` finds ten files and
      `>=3.12` appears in none of them.
- [ ] 1.2 Make the toolchain install Python 3.14 alone, bind ETHOS 0.2.0-beta.14 and run
      `tests-3.14`: `.config/mise/config.toml` declares `python = ["3.14.10"]` and
      `"github:HengYangDS/ethos" = "0.2.0-beta.14"`, and its `check` task names `tests-3.14`;
      regenerate `.config/mise/mise.lock` with the native command and the projected workflow with
      `ethos lane project`; done when `mise install --locked` resolves, the lock names no 3.12 or
      3.13 entry, `ethos --version` in the lane reports 0.2.0-beta.14, and
      `ethos lane project --check` passes.
- [ ] 1.3 Remove the gate `python-matrix` from `.ethos/profile.toml`, since the gate `behavior` runs
      the one declared interpreter, and target `py314` in `.config/checks/ruff/ruff.toml` and `3.14`
      in `.config/checks/ty/ty.toml`; done when `git grep 'tests-3.13\|py312\|"3.12"'` finds none
      of them in those files and the interpreter-matrix tests pass.
- [ ] 1.4 Move the two runtime constants and the scaffold template to the floor; done when
      `_ACTIVE_MIN_PYTHON` is `3.14`, `PYTHON_TARGET_FLOOR` is `>=3.14`, the scaffold writes
      `>=3.14,<3.15`, and the tests that read them pass.
- [ ] 1.5 Re-resolve `uv.lock` for the narrower range; done when `uv lock --check` passes and the
      lock records the 3.14 range.
- [ ] 1.6 Take what 3.14 offers where it removes work: Ruff's `UP` rules at `py314` (257 findings,
      and five in the code added since) are fixed and the tree formatted,
      `annotationlib.get_annotations` replaces the `get_type_hints` call and its `__annotations__`
      fallback in `typing/type_hints.py`, and `uuid.uuid7` replaces
      `uuid.uuid4` for the event and correlation identifiers; done when `ruff check --select UP`
      finds nothing, `get_type_hints_cached` is covered by its kept tests, and no `uuid4` remains in
      the core's context or the adapters' events.
- [ ] 1.7 Release the urllib error responses the code discards: `HttpStatusError.close` closes the
      cause it keeps, the API source calls it for each status it retries, and the DolphinScheduler
      control closes the error whose body it reads; done when the tests that assert each release
      pass with warnings as errors.

## 2. Restate the requirements

- [ ] 2.1 The `package-isolation` requirement "Packages Declare The Supported Python Range" states
      `>=3.14,<3.15` and the single exercised version; the `layer-direction` scenario names the 3.14
      floor; the `pipeline-ir` scenario names the 3.14 epoch; done when
      `openspec validate python-range-314 --strict` passes and no accepted spec of this repository
      names 3.12 or 3.13 as a supported version.

## 3. Follow through the documents

- [ ] 3.1 The README, `AGENTS.md`, `CONTRIBUTING.md`, the five guides, the release README and the four
      example notebooks state 3.14 as the floor and name `tests-3.14`; the changelog gains its entry
      under `Breaking`; DR-0032 is amended to rule the range and to say how the earlier records'
      compatibility notes are read; done when no tracked text outside records dated before this
      change, the changelog's history and the archived Changes states 3.12 or 3.13 as a supported or
      default version, read from every line that `git grep -n '3\.12\|3\.13'` finds.
- [ ] 3.2 Run the thirteen gates that run alone on the lane's tree, then the whole proof; done when
      each passes on the tree that is committed.

## Workflow follow-up

- The whole proof, the landing and the publication by ETHOS's flow; then the archive of this Change,
  a second proof on the archive commit, the publication of `main` then `dev`, and the retirement of
  the lane.

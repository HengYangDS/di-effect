# Proposal: Harden Policy Cache Hit Coverage

---

## Why

Python quality proof is too slow when hot policy runs still spawn expensive tools after equivalent
cache state already exists. The current gap is not the tool choice itself; it is target ownership
drift between CLI runtimes, scoped cache keys, and policy preflight probes.

`pydoclint` can receive default or explicit directory targets that are not cacheable until resolved
to concrete Python files. `mypy` can run the config-owned full target set with no explicit paths,
but that mode previously had no safe cache key or preflight equivalent.

Strict quality audits can also become cold again when work moves through linked task worktrees and
then publishes from the primary checkout. The audit cache file is worktree-local, and its repo-state
runtime token embeds checkout-specific path metadata, so equivalent proof is not portable across the
checkout family.

---

## What Changes

In scope:

- Expand `pydoclint` default and directory targets to concrete Python files before scoped cache
  evaluation.
- Add a dedicated `mypy` full-config cache key for no-explicit-target runs whose `[tool.mypy].files`
  scope resolves to concrete Python files.
- Align policy preflight probes with the same target semantics so hot policy runs can skip process
  startup.
- Preserve explicit target failure semantics so missing `--targets-file` inputs remain cache misses.
- Make strict-audit default cache storage shared by linked worktrees, while preserving explicit
  cache path overrides.
- Make strict-audit repo-state runtime fingerprints worktree-neutral for repo-owned config inputs.

Out of scope:

- Replacing `mypy`, `pydoclint`, Ruff, or the canonical proof tool selection.
- Weakening lint, type, docstring, or CI gates.
- Adding a parallel cache framework or a new policy runtime owner.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=policy-cache-hit-coverage; reuse=extend; change=Python quality proof
  cache coverage includes config-owned `mypy` full runs and concrete-file `pydoclint` target
  expansion while preserving explicit target-resolution cache misses, and strict-audit cache hits
  remain reusable across linked task and primary worktrees; facet:surface=cli,schema;
  facet:lifecycle=validation

---

## Impact

- Affected code/tests:

  - `di-effect repo check quality mypy`
  - `di-effect repo check quality pydoclint`
  - `di-effect repo check quality strict-audits`
  - `di-effect policy run --mode full --profile full-cached`
  - `tests/unit/di_effect_tooling/python/cli/test_mypy.py`
  - `tests/unit/di_effect_tooling/python/cli/test_pydoclint.py`
  - `tests/unit/di_effect_tooling/docs/quality/test_strict_audits.py`
  - `tests/unit/di_effect_tooling/repo/policy/runtime/test_preflight_python.py`
  - `tests/unit/di_effect_tooling/repo/policy/runtime/test_preflight_quality.py`

- Interfaces, migrations, or operational risks:

  - Cache files keep their existing versions and scoped-entry format.
  - No command-line flags change.
  - Hot policy runs may skip more Python quality processes when cache entries are fresh.
  - Strict-audit default caches become shared within a linked worktree family; explicit
    `--cache-path` and `DI_EFFECT_STRICT_AUDITS_CACHE_PATH` remain authoritative overrides.

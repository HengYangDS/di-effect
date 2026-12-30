# Design: Repository Audit Fixes

## Context

The 2026-12-30 audit listed 38 findings in priority order (must-fix: authorization gaps, path
traversal, credential forwarding, unsafe deserialization, silent data corruption, wrong
results in the injector; should-fix: concurrency and persistence hazards). Each finding has
one semantic owner: the module whose rule is wrong. The fixes correct those owners and add a
focused regression test for each; no new abstraction is introduced except one shared WSGI
helper module that removes an existing duplicate.

## Goals / Non-Goals

- Goals: every finding fixed at its owner; one regression test per finding that fails without
  the fix; no new dependency; no public API removed.
- Non-Goals: redesigning the packages; performance tuning beyond the lock scope fix; new
  features named by no finding.

## Decisions

- **Data map metadata.** A dataset with no producer takes its consuming pipeline's spec, not the
alphabetically first spec.
- **Gateway condition keys fail closed.** `AgentReadGateway` evaluates `purpose` and
  `expires_at`. A rule carrying `environment`, `region`, `classification` or `licence` cannot be
  evaluated by the gateway from the read request, so the rule does not admit a read until the
  gateway can evaluate it. This is the safe default; rules without those keys are unchanged.
- **Shared WSGI helpers.** `_Environ`, `_ExcInfo`, `_Write`, `_StartResponse`, `_respond` and the
  no-redirect opener move to one private module used by the gateway edge and the OAuth bridge,
  because the two copies already diverged once.
- **Atomic writes by one helper.** `write_text`, the JSON writers and the TOML writer write a
  sibling temporary file and `os.replace` it, so an interrupted write keeps the previous file.
- **Checkpoint store lock.** The single-file store takes an exclusive advisory lock (`fcntl`)
  around its read-modify-write; the per-key directory layout is unchanged.
- **DuckDB sink types.** The sink scans every row for column types (NULL yields, int widens to
  double with a float, str is TEXT) and refuses rows whose key set differs from the columns.
- **Overwrite in a transaction.** DuckDB and SQLite overwrite runs DROP, CREATE and every insert
  in one transaction so a failed insert restores the previous table.
- **Request-scope storage.** The async scope's request context is a mutable holder shared by
  the task tree instead of a write-once `ContextVar` copy.
- **Plan cache key.** `comp_cache_key` includes the computation's effect; the plan's stored
  effect and the caller's now agree by key.
- **Global cache identity.** The cache id includes the injector's resolution-registry identity
  so two injectors in one process never share entries.

## Risks / Trade-offs

- Failing closed on unevaluated condition keys may refuse rules that relied on them being
  ignored; those rules were never enforced, so refusing is the intended behaviour.
- The shared WSGI helper changes the OAuth bridge's response helper shape; its tests cover the
  status and body.

## Migration

None: no stored format changes except the Redis cache value encoding (JSON replaces pickle;
entries written under the old encoding become cache misses).

# Proposal: Repository Audit Fixes

## Why

A whole-repository audit of the nine packages (read-only, 2026-12-30) found 38 defects across
correctness, security and data-integrity: authorization conditions the read gateway ignores,
two path-traversal gaps (resource URI, `init-pack --type`), a credential-forwarding redirect in
the OAuth bridge, unsafe cache deserialization, silent numeric corruption in the DuckDB sink,
a non-atomic overwrite, and wrong results in the injector (plan cache key, global cache,
async request scope, failed registration, `NameKey` equality). All of them are fixed in one
Change so each has its regression test and the repository stays consistent.

## What Changes

- Core injector: request-scope instances are shared across concurrent resolutions; the plan
  cache key includes the computation's effect; the global cache is keyed by injector identity;
  a failed registration leaves the registry as it was; `NameKey` equality ignores `display`;
  `safe_encode` flags only ancestor cycles; `di.plan.run` error events cover every exception;
  async scope waiters are released on any `BaseException`.
- Data kit: the CDC minute token converts past 24 hours; the DuckDB sink infers column types
  from every row and refuses mismatched key sets; overwrite runs in one transaction; the
  single-file checkpoint store serialises concurrent writers; Kafka events carry a sequence
  number and millisecond timestamps; CSV type inference keeps leading zeros; a dataset with no producer takes its consuming
  pipeline's metadata; a multi-output step stores every declared output; raw
  landing checks order-key uniqueness; `require_positive_int` refuses non-integers.
- Governance and adapters: the read gateway fails closed on condition keys it cannot evaluate;
  team slugs must be unique; the OAuth bridge refuses redirects and bounds the request body;
  Redis cache values are JSON and `clear` deletes only its own keys; SQLAlchemy `fetch_sql`
  uses the transaction connection; the Postgres event store rolls back on failure; the gateway
  edge refreshes keys outside the lock; FTP validates the path before connecting; WSGI helpers
  are shared; a failed DolphinDB session is discarded from the pool.
- Stdlib, CLI and orchestration: resource URIs and `init-pack --type` refuse path traversal;
  an explicit empty environment mapping no longer falls back to the host environment; an empty
  environment variable does not override a default; a dotenv key without a value is skipped;
  file writes are atomic; `doctor` `-` output is raw and plugins cache works under `--json`;
  date-only strings cast to midnight consistently; `StreamContext` refuses booleans.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None: each change restores the behaviour the existing requirements already state, so no spec delta is written.

## Impact

- `packages/di-effect-core`, `di-effect-data`, `di-effect-adapters`, `di-effect-governance`,
  `di-effect-stdlib`, `di-effect-cli`, `di-effect-orchestration` source files and their unit
  tests under `tests/unit/`.
- Out of scope: new features, public API additions, docs outside the code docstrings.

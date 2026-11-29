# Design: Refresh The Supply To Its Latest Stable Releases

## Context

See `proposal.md` for why. The facts below were read on 2026-11-29 at `dev` commit `4f52848d1`.

- The Mise configuration pins Python 3.12.16, 3.13.18 and 3.14.10, `uv` 0.13.9, `gitleaks` 8.30.1 and the ETHOS
  release; `mise latest` under its 24-hour age gives the same versions except `uv` 0.13.10.
- `pyproject.toml` pins the build backend (`hatchling` 1.33.0, `editables` 0.6), both the newest stable
  releases older than 24 hours on PyPI, and declares two conflicts: the extra `openmetadata` of
  `di-effect-governance` cannot be installed with the extras `boto3` or `all` of `di-effect-adapters`. uv
  therefore resolves the workspace in several resolutions, one of them with `openmetadata` included.
- `openmetadata-ingestion` 2.1.1.0, its newest stable release, pins `tabulate` 0.9.0, `antlr4-python3-runtime`
  4.9.2 and `cached-property` 1.5.2, asks for `httpx~=0.28.0`, caps `sqlalchemy` below 2.1, and depends on
  `collate-sqllineage` 2.1.9, which pins `sqlglot` 29.0.1, and on `collate-sqlfluff` 3.5.3, which caps `click`
  below 8.4.0. Releases 2.1.x ask for `boto3>=1.43.101`, which the `boto3` extra's range admits;
  the floor `openmetadata-ingestion>=1.13.0.0` still admits the releases 1.13.0.0 to 2.0.x, which do not. Three comments of the
  manifests said that every release caps `boto3`, and one that the extra pins an ANTLR runtime that other
  extras exclude (only `dagster` limits it, below 4.14).
- The group `check` pins `deptry` 0.25.1, `import-linter` 2.16, `pip-audit` 2.10.1, `ruff` 0.17.5 and `ty`
  0.0.104; the newest releases older than 24 hours are 0.25.1, 2.17, 2.10.1, 0.17.6 and 0.0.112.
- Three relocks were run on a scratch copy of the tree (not in the lane):
  - A single `uv lock --upgrade`: 73 packages change, and six move to a lower version in every resolution:
    `sqlalchemy` 2.1.9 to 2.0.58, `click` 8.5.1 to 8.3.3, `sqlglot` 30.31.0 to 29.0.1, `tabulate` 0.10.0 to
    0.9.0, the ANTLR runtime 4.11.1 to 4.9.2 and `cached-property` 2.0.1 to 1.5.2. Asked for `sqlalchemy>=2.1`,
    uv gives every resolution 2.1.9 and takes `openmetadata-ingestion` back to 2.0.3.0; asked for the newer
    `click`, `sqlglot` or `tabulate`, it finds no solution for the resolution with `openmetadata`. So only that
    resolution needs the older versions, and uv reuses them in the others. (Against this Change's lock a
    single upgrade would lower seven: `httpx`, which that resolution holds at 0.28, joins them.)
  - The old lock with every other package upgraded by name: no package moves lower, and the six keep their
    old newer versions outside the `openmetadata` resolution; `sqlglot` and the ANTLR runtime stay one step
    behind their newest admitted releases (30.35.0 and 4.13.2; `metricflow` asks for `sqlglot>=20`, `dagster`
    for the runtime below 4.14).
  - Two passes: `uv lock --upgrade` with the extra `openmetadata` and its conflicts left out, then `uv lock`
    with both restored, so that the first pass's versions are the second's preferences: 71 packages change,
    one is added, no package's newest version is lower (inside the `openmetadata` resolution `sqlalchemy` is,
    as its new cap asks), and each resolution holds the newest release that its ranges admit.
    (Counted per package name; with the three check tools the lane's lock changes 74.)

## Goals / Non-Goals

**Goals:**

- Each resolution of the lock holds the newest stable release that the declared ranges admit at the 24-hour age.
- The Mise tools hold their newest stable releases within the Python range 3.12 to 3.14.

**Non-Goals:**

- Moving the ETHOS pin or the files that its model generates; they move with a binding of a new ETHOS release.
- Changing a declared dependency range, an extra or the conflicts. Whether `openmetadata` should join `all`
  now that its releases 2.1.x admit the `boto3` extra's range, and how the kit talks to OpenMetadata, belong to the
  Change `data-platform-companion-services`.

## Decisions

- **Relock in two passes.** The first pass leaves out the extra `openmetadata` and its conflicts and upgrades;
  the second restores them and locks without upgrading. Only `uv.lock` keeps the result. Alternatives: a single
  `uv lock --upgrade`, which lowers six shared packages for every test environment to what one optional extra
  pins; the old lock with every other package upgraded by name, which leaves two packages behind their newest
  admitted releases and depends on what an old lock happened to hold.
- **Say so where the lock is declared.** A comment beside the conflicts in `pyproject.toml` states that a single
  `uv lock --upgrade` gives every resolution the versions of the `openmetadata` one, and how the two passes avoid
  it. A refresh is rare and the comment sits where it is read; a task that edits the manifest to relock would
  be a script that rewrites a declaration.
- **`uv` before the relock.** The pin moves first, so the lock is written by the uv that the checks then use.
- **The check tools move too, and their findings are answered.** The direction names every pin; a tool held
  back would judge the code by an older rule than its release. `ty` 0.0.112 reports that `attrs.asdict`
  receives an object it cannot narrow after the `hasattr(obj, "__attrs_attrs__")` check; `attrs.AttrsInstance`
  cannot be checked at run time, so a `cast` after that check answers it, as the module already does for its
  other checked branches.
- **The comments say what is true of the new lock.** Which releases cap `boto3`, and that the extra installs
  on its own because the root declares the conflicts; whether the extra should join `all` stays with
  `data-platform-companion-services`.

## Risks / Trade-offs

- [A newer release fails a gate] → The package is held at the newest release that passes, by a constraint in
  `pyproject.toml` that names the reason; the commit says so.
- [Someone runs a single `uv lock --upgrade` later] → The comment beside the conflicts says what happens; the
  next relock repeats the two passes.
- [The `openmetadata` resolution keeps older shared packages] → It is installed on its own, as before; what
  it pins is its own. Seven packages keep two versions; `sqlalchemy` is lower there than before (2.1.9 to
  2.0.58), the newest that 2.1.1.0's cap admits.
- [A single `uv lock --upgrade` started from this lock] → It would lower those seven in every resolution.

## Migration Plan

Nothing to migrate: the packages' declared ranges do not change. Rollback is a revert of this Change's commit.

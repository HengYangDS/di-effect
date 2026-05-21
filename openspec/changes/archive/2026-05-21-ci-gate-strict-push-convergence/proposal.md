# Proposal: ci-gate-strict-push-convergence

---

## Why

The repository was synchronized with `dev` and `master` aligned, but the strongest publication proof
was not clean: strict push still failed on portability and text-boundary policy, and the Docker CI
gate failed before the full pipeline could execute because the gate image missed required formatter
tools. A closeout that relies on `push=skip` would bypass the proof lane rather than restore it.

## What Changes

In scope:

- Route skills opportunity and activation checks through canonical text and TOML helper surfaces.
- Route TOML test fixtures through the test TOML helper instead of direct `Path.write_text(...)`.
- Install `taplo` and `shfmt` in the autonomy Docker gate image and include them in gate
  healthchecks.
- Make Docker gate invocations use the explicit container Python contract instead of host pixi
  readiness.
- Align local full CI test execution with hosted CI by retaining coverage artifacts while keeping
  repository-wide coverage fail-under outside the test-stage gate.
- Pre-filter repo Python subprocess-env policy scans with execution and repo-module text signals
  before AST analysis.
- Normalize pre-commit-discovered YAML, JSON, and `py.typed` formatting drift as tracked output.
- Remove retired responsible-agent alias fixture text from skill opportunity and proof tests so
  strict publication can run the full residue-boundary policy.
- Adapt the pyan architecture graph runtime for Python 3.12 generic type-parameter scopes so hosted
  architecture jobs pass instead of failing after policy/pre-commit succeed.

Out of scope:

- Weakening branch-publication policy.
- Reintroducing `push=skip` as a closeout path.
- Publishing local-only `task/*` or `integration/*` branches.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=strict-push-proof; reuse=extend; change=Strict publication proof
  must repair skills-system text/TOML boundary drift through canonical helpers before branch
  synchronization; facet:surface=cli; facet:lifecycle=validation
- `runtime-readiness`: subject=docker-ci-gate; reuse=extend; change=Docker CI gate images must ship
  the formatter/runtime tools required by hosted-CI-equivalent pre-commit and must run under an
  explicit container Python contract; facet:surface=cli,schema; facet:lifecycle=validation
- `architecture-modeling`: subject=pyan-architecture-graphs; reuse=extend; change=Architecture graph
  generation must tolerate Python 3.12 generic type-parameter scopes in the pyan adapter;
  facet:surface=cli; facet:lifecycle=validation

## Impact

- Affected code/tests:

  - `di-effect`
  - `tools/autonomy/Dockerfile`
  - `tools/autonomy/docker-compose.autonomy-dev.yml`
  - local CI pipeline planning and repo Python subprocess-env policy scanning
  - skills opportunity and activation model modules under `di_effect_tooling.repo`
  - skills opportunity unit tests that create TOML fixtures
  - skills proof/opportunity tests that exercise metadata and relation-proof vocabulary
  - pyan architecture graph runtime and focused architecture graph tests
  - pre-commit-normalized YAML, JSON snapshot, and `py.typed` marker files

- Interfaces, migrations, or operational risks:

  - Local host invocations still require canonical pixi unless an explicit break-glass or hosted CI
    contract is present.
  - Docker gate invocations now declare `/usr/local/bin/python` as the container runtime and rely on
    `DI_EFFECT_IN_DOCKER_GATE=1` for that boundary.

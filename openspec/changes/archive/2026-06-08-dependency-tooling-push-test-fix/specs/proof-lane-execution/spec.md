# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Push Proof-Lane Tests Remain Fixture-Current And Environment-Isolated

Push proof-lane tests that validate generated contract fixtures or scoped CLI target handling MUST
remain deterministic under the same environment used by pre-push hooks.

#### Scenario: module dependency contract fixtures include declared dependency edges

- GIVEN a module dependency contract permits a repository-local dependency edge
- WHEN the default contract fixture test asserts allowed dependency targets
- THEN the fixture MUST include that declared target
- AND the test MUST fail when the generated contract projection and expected fixture diverge

#### Scenario: scoped-target entrypoint tests avoid shared push cache state

- GIVEN a CLI entrypoint test asserts explicitly parsed positional paths
- AND the entrypoint also accepts a `--targets-file` option
- WHEN the test runs under a pre-push environment that may have populated shared scoped-target cache
  files
- THEN the test MUST use isolated targets-file state for parser assertions
- AND runtime tests MAY cover merge semantics separately with controlled targets-file contents

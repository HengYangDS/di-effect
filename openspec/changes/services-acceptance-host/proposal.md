# Proposal: The Service Tests Leave the Full Proof

## Why

The `services-acceptance` gate fails on the macOS GitHub runner. That runner has no Docker
daemon, so the `services` Nox session cannot start the Compose stacks; the gate exits 1 and the
full proof blocks. The CI pipeline runs the full proof on both `ubuntu-24.04-arm` and
`macos-latest` on every push to dev and main, so publishing `services-acceptance` made the dev
and main CI runs of 2027-01-01 fail on macOS. ETHOS 0.3.0-beta.3 gives a gate no way to state a
host condition: a gate is either in the proof's gate set on every host or not in it, and its
exit code is the whole verdict. A proof gate therefore has to be satisfiable on both CI
runners.

The owner chose on 2027-01-01 to wire the service tests into a periodic check or the proof
(「按照你的建议」). The proof cannot hold the gate while the macOS runner has no Docker daemon,
so the service tests move to a weekly scheduled check on the owner's host.

## What Changes

- Remove the `services-acceptance` gate from `.ethos/profile.toml` and from
  `proof.code_correctness_gates`.
- Remove its unit test from `tests/unit/repository/test_proof_gates.py`.
- Supersede DR-0110 with DR-0111, which records the CI failure, the ETHOS gate contract and the
  weekly scheduled check on the owner's host; mark DR-0110 superseded in its front matter and
  in the decisions index.
- Restore CONTRIBUTING and the tools README to say the service tests run manually, naming the
  scheduled check.
- Remove the `The proof runs the service tests` requirement from `repository-checks`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repository-checks`: the requirement that the full proof runs the service tests is removed.

## Impact

- `.ethos/profile.toml`, `tests/unit/repository/test_proof_gates.py`.
- `docs/decisions/dr-0110-services-acceptance.md`, `docs/decisions/dr-0111-services-acceptance-host.md`
  (new), `docs/decisions/README.md`, `CONTRIBUTING.md`, `tools/README.md`.
- `openspec/changes/services-acceptance-host/` (this change).
- The scheduled task runs on the owner's host, not in this repository.

# Tasks

## 1. Decision record

- [x] 1.1 Write DR-0111 in the record form and mark DR-0110 superseded in its front matter and the decisions index. Done when the index lists DR-0110 as superseded by DR-0111 and DR-0111 names the CI failure and the weekly check.

## 2. Revert the gate

- [x] 2.1 Remove the `services-acceptance` gate from `.ethos/profile.toml` and its unit test from `tests/unit/repository/test_proof_gates.py`, and remove the requirement from `repository-checks`. Done when the profile declares no such gate and the spec delta removes the requirement.

## 3. Documentation

- [x] 3.1 Restore CONTRIBUTING and the tools README. Done when both say the service tests run manually and name the scheduled check.

## 4. Checks

- [x] 4.1 Run OpenSpec validation, Ruff, Prettier, the type check and the repository unit tests. Done when all pass.

## 5. Review fixes

- [x] 5.1 Resolve the independent review findings: repeat the superseded banner under each DR-0110 section heading, and give the REMOVED delta its Reason and Migration lines.

# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: GitLab And Local Fast Proof Lanes Converge On The Maintained Runtime Slice

Hosted GitLab and local fast proof lanes MUST execute the same maintained Python runtime matrix,
MUST install the authoritative development dependency manifest for that slice, and MUST keep the
universal-gate mirror enabled by default so local and remote proof stay behaviorally aligned.

#### Scenario: hosted and local matrices only advertise supported Python minors

- GIVEN the repository publishes hosted GitLab and local matrix proof lanes
- WHEN those lanes declare their Python runtime coverage
- THEN both surfaces MUST limit the maintained matrix to the supported Python 3.10-3.13 slice
- AND unsupported older minors MUST NOT remain in the tracked matrix declarations

#### Scenario: fast proof bootstrap uses the authoritative dev requirements manifest

- GIVEN a hosted GitLab or local fast proof lane provisions Python dependencies for the changed
  proof slice
- WHEN the lane chooses its tracked development dependency source
- THEN it MUST install from `.config/requirements/requirements-dev.txt`
- AND it MUST NOT prefer a dev lockfile that omits required direct dependencies for the slice

#### Scenario: local pre-push mirror keeps the universal gate blocking by default

- GIVEN a developer runs the local pre-push proof mirror with default settings
- WHEN the mirror builds its semantic proof steps
- THEN the universal gate MUST remain enabled unless the operator explicitly disables it through the
  tracked override surface
- AND the local proof expectation MUST stay aligned with the hosted semantic gate contract

# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Python 3.12 Epoch Optional Pydantic Proof Lanes Are Pydantic 2 Only

Hosted and local optional pydantic proof lanes in the Python 3.12 terminal epoch MUST generate,
install, and execute terminal `optional-pydantic{,-profile}` groups and MUST NOT retain
`optional-pydantic1` or `optional-pydantic2` requirement, lock, install, or hosted CI proof
surfaces.

#### Scenario: optional pydantic artifact generation omits pydantic1

- GIVEN optional requirement artifacts are generated from package extras
- WHEN the generator writes pydantic proof inputs
- THEN it MUST write the base `optional-pydantic` group and profile groups
- AND it MUST NOT write `requirements-optional-pydantic1.txt`
- AND it MUST NOT write `requirements-optional-pydantic2.txt`

#### Scenario: hosted pydantic smoke rejects historical split groups

- GIVEN a hosted optional pydantic smoke script receives a group and lockfile
- WHEN the group is `optional-pydantic1` or `optional-pydantic2`
- THEN the script MUST reject the invocation before installing dependencies

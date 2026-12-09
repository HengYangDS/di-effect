## ADDED Requirements

### Requirement: The proof runs the declared environment setup

The full proof MUST render the repository's declared environment setup, the task both CI
pipelines run before the proof, and MUST fail when that task does not render. A declaration the
pipelines cannot start MUST NOT reach them with a passing proof.

#### Scenario: the declared setup is rendered by the proof

- GIVEN a checkout whose declared environment setup task is present
- WHEN the full proof runs
- THEN it renders that task and reports the gate's outcome from the render's exit code

#### Scenario: a setup that cannot render fails the proof

- GIVEN a declared environment setup task that does not render
- WHEN the full proof runs
- THEN that gate MUST fail and the proof MUST NOT report itself as proven

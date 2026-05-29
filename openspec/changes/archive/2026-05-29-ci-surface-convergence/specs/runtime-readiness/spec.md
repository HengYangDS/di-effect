## MODIFIED Requirements

### Requirement: Hosted CI Bootstrap Uses Explicit Repository Wrapper And Python Contracts

Hosted CI and local CI emulation MUST resolve the repository `di-effect` wrapper and Python runtime
contracts through repo-owned CI helpers before invoking repository gates.

#### Scenario: CI bootstrap surfaces use role-based config paths

- GIVEN `.config/ci` contains hosted templates, local emulator configs, shell helpers, and policy
  data
- WHEN hosted CI templates or local emulator defaults resolve those surfaces
- THEN executable shell helpers MUST live under `.config/ci/scripts/`
- AND hosted CI source templates MUST live under `.config/ci/templates/hosted/`
- AND local emulator configs MUST live under `.config/ci/emulators/`
- AND static CI policy data MUST live under `.config/ci/policies/`

#### Scenario: shared dependency bootstrap retries interrupted downloads

- GIVEN a hosted or emulated CI job installs repository Python dependencies
- WHEN pip or uv dependency download fails because the network stream is interrupted or times out
- THEN the install command MUST be retried by the repo-owned Python dependency installer within a
  bounded attempt budget
- AND the retry MUST apply before docs, policy, tests, or runtime dev-toolchain gates run
- AND non-portability jobs MUST still validate the root default Python runtime before repository
  gates run

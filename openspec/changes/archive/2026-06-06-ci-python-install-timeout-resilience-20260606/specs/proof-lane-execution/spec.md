# proof-lane-execution Delta

---

## ADDED Requirements

### Requirement: Hosted Python Dependency Installs Use Bounded Uv HTTP Timeouts

Hosted and emulator Python dependency install lanes MUST route uv installs through the shared
repository installer with a bounded HTTP timeout that is overridable by runner environment.

#### Scenario: shared Python installer exports bounded uv timeout

- GIVEN a hosted or emulator CI lane installs Python dependencies through
  `.config/ci/scripts/install_python_dependencies.sh`
- WHEN the helper invokes `uv pip install`
- THEN the helper MUST export `UV_HTTP_TIMEOUT` before invoking uv
- AND the default timeout MUST be longer than uv's short request default
- AND a runner-provided `UV_HTTP_TIMEOUT` or repository `DI_EFFECT_CI_UV_HTTP_TIMEOUT` value MUST
  remain able to override the default.

## MODIFIED Requirements

### Requirement: Docker-First Runtime

All agent tools and services MUST be runnable via Docker Compose without requiring local
installation of tool-specific runtimes.

#### Scenario: Temporal compose image policy follows the tracked UI image

- GIVEN `tools/autonomy/docker-compose.temporal.yml` declares the Temporal UI image
- WHEN `di-effect repo check runtime temporal governance` validates the Temporal runtime image
  policy
- THEN the required Temporal UI image token MUST match the tracked Compose UI image
- AND a stale prior Temporal UI image token MUST fail the governance check instead of blocking the
  current Compose runtime

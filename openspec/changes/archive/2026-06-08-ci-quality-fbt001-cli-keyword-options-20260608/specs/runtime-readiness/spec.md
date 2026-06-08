# Delta for runtime-readiness

---

## MODIFIED Requirements

### Requirement: Temporal Runtime Doctor Poller Readiness Controls

Temporal runtime doctor MUST allow callers to set Temporal address and task-queue probe inputs
together with minimum workflow and activity poller thresholds before reporting readiness.

#### Scenario: Temporal compose image policy follows governed runtime versions

- GIVEN `tools/autonomy/docker-compose.temporal.yml` declares the governed Temporal runtime images
- WHEN the Temporal runtime governance check validates required compose images
- THEN its required image policy MUST match the compose surface versions for the Temporal server,
  admin tools, and UI services
- AND a compose image version refresh MUST update the governance policy in the same closeout scope

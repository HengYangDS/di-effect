# Delta for Control Plane Coordination

---

## MODIFIED Requirements

### Requirement: Claims Fail Closed On Unsafe Active Coordination

Claim acquisition MUST inspect active local coordination state before writing a lease.

#### Scenario: stale lease takeover records evidence without process termination

- GIVEN the target task already has a lease file older than its declared TTL
- WHEN claim acquisition runs with explicit force intent and a non-empty force note
- THEN the control-plane MUST validate the stale lease and force note before replacing lease state
- AND the replacement lease MUST record previous task, agent, checkout, branch, execution, TTL, age,
  lease path, and takeover kind
- AND the lease-acquire event MUST carry the same takeover evidence
- AND claim acquisition MUST NOT terminate local app-server, IDE, terminal, or chat processes

# Spec: Multi-Agent Coordination Hardening

---

## Subject: git-automation-safety

---

## ADDED Requirements (testing-hardening)

### Requirement: REQ-GIT-001

The agent MUST use isolation branches.

#### Scenario: agent-branch-strategy

- When an agent commits changes for a task.
- Then the agent MUST use an isolation branch named `agent/<agent_id>/<task_id>`.
- And the commit MUST include standard footers for task and agent identity.

### Requirement: REQ-GIT-002

The CLI MUST use atomic repository locking.

#### Scenario: atomic-git-locking

- When multiple agents attempt to commit to the same local repository concurrently.
- Then the CLI MUST use `git.lock` to ensure serial access to the index.

---

## Subject: testing-hardening

---

## ADDED Requirements

### Requirement: REQ-TEST-001

The system MUST prevent claim overlap.

#### Scenario: verify-claim-isolation

- When a task is claimed by one agent.
- Then any other agent MUST be blocked from claiming the same task unless the `--force` flag is used.
- And the integration tests MUST prove this isolation.

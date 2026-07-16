# Proposal: Staged Credential Admission

---

## Why

The default local pre-commit lane omits the repository's versioned gitleaks hook, so a plaintext
credential can be committed before the manual or hosted secret scan runs. The macOS metadata-only
guard is useful locally but must not become a required dependency for contributors or CI.

---

## What Changes

In scope:

- Add repository-versioned staged gitleaks protection to both default fast and canonical full
  pre-commit lanes.
- Preserve the full lane's existing manual gitleaks scan and the tracked Python hook runtime.
- Prove ordinary staged work passes, a synthetic credential is rejected with redaction, and no
  workstation-only scanner becomes a repository requirement.

Out of scope:

- No credential values, tokens, private keys, clipboard input, or password fields are read or
  persisted.
- No change to GitLab CI, remote publication, secret manager, or existing full gitleaks report
  semantics.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=staged-credential-ingress; reuse=extend; change=the default commit-time
  proof lane rejects staged credential patterns through the versioned gitleaks policy before normal
  pre-commit orchestration; facet:lifecycle=validation; facet:surface=cli;
  facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `.pre-commit-config.yaml`
  - `.pre-commit-fast.yaml`
  - focused gitleaks contract tests
  - `openspec/specs/proof-baseline/spec.md`

- Interfaces, migrations, or operational risks:

  - The checked-in gitleaks policy is the portable required defense; workstation credential
    governance remains supplemental only.

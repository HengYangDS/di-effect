## ADDED Requirements

### Requirement: GitLab Project Governance Surface Is Observed Explicitly

GitLab project-facing governance MUST distinguish tracked repository truth from provider observation
evidence. Remote project metadata, branch protection, license detection, and commit signature
verification MUST be classified as read-only evidence inputs so UI labels such as `Unverified` can
be traced to a concrete provider surface before maintainers change repository policy or content.

#### Scenario: GitLab project metadata observation names the failing surface

- GIVEN a retained GitLab project API payload is supplied to the GitLab governance checker
- WHEN the payload omits required project-surface discovery fields or reports disabled required
  project features
- THEN the checker MUST report the project metadata surface explicitly
- AND it MUST keep tracked root project files as repository truth rather than treating GitLab
  metadata as a second content authority

#### Scenario: GitLab branch protection observation separates developer push from maintainer closeout

- GIVEN retained GitLab protected-branch payloads are supplied to the GitLab governance checker
- WHEN `dev` or `master` branch protection allows ordinary developer direct push or force push
- THEN the checker MUST report branch-protection drift
- AND maintainer-only direct push MAY remain valid when the tracked policy declares it as closeout
  or break-glass publication authority

#### Scenario: GitLab commit signature observation is distinct from project metadata

- GIVEN a retained GitLab commit-signature payload is supplied to the GitLab governance checker
- WHEN the payload reports a non-verified status or unsupported signature type
- THEN the checker MUST report commit-signature drift explicitly
- AND the checker MUST NOT classify that failure as license, wiki, README, or CI/CD project-surface
  drift

#### Scenario: GitLab license detection observation is distinct from commit verification

- GIVEN a retained GitLab project API payload with license detection fields is supplied to the
  GitLab governance checker
- WHEN the license key or license URL does not match the tracked project-surface policy
- THEN the checker MUST report license-detection drift explicitly
- AND the checker MUST NOT classify that failure as commit-signature verification drift

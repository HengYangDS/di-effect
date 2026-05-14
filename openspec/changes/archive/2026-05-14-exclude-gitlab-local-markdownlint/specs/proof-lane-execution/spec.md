# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Markdownlint Proof Lanes Exclude GitLab Local Runtime Artifacts

Markdownlint proof lanes MUST exclude generated GitLab local runtime artifacts while continuing to
lint repository-authored Markdown surfaces.

#### Scenario: local CI residue stays outside markdownlint scope

- GIVEN GitLab local emulation has created files under `.gitlab-ci-local/`
- WHEN repository docs checks run markdownlint with the canonical default or strict config
- THEN markdownlint MUST ignore `.gitlab-ci-local/**`
- AND generated Docker build copies, cache archives, and third-party package README files under that
  root MUST NOT produce repository documentation findings

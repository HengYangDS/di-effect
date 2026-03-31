# Proof Lane Execution Specification Delta

---

## ADDED Requirements

### Requirement: GitLab Linux Proof Lanes Bootstrap Required Base Tools On Slim Images

GitLab Linux proof lanes that start from slim Python base images MUST ensure the base tools needed
by repository proof steps exist before policy, hook, or external-tool download stages run.

#### Scenario: slim image jobs install missing base tools before gitleaks and policy checks

- GIVEN a GitLab proof-lane job starts from a slim Python container image
- AND the image is missing `git`, `curl`, or CA certificates
- WHEN the shared `before_script` initializes the job
- THEN it MUST install the missing tools through the available distro package manager
- AND later proof steps MUST be able to inspect git state and download external tools without
  assuming those binaries were preinstalled

#### Scenario: images that already contain the required tools avoid redundant bootstrap

- GIVEN a GitLab proof-lane job starts from an image that already provides `git`, `curl`, and CA
  certificates
- WHEN the shared `before_script` initializes the job
- THEN it MUST leave the base image unchanged
- AND the proof lane MUST continue directly to the Python dependency bootstrap

#### Scenario: OpenSpec-sensitive policy diffs prewarm MCP evidence before policy gates

- GIVEN a hosted proof-lane policy job resolves a changed-only diff
- AND that diff touches `openspec/` or the governed OpenSpec bridge/runtime surfaces
- WHEN the job prepares to execute changed-only policy gates
- THEN it MUST install the runtime prerequisites needed by the OpenSpec MCP bridge
- AND it MUST run an OpenSpec MCP smoke check before invoking the policy gate entrypoint
- AND the policy lane MUST emit fresh OpenSpec invocation evidence for downstream proof checks

#### Scenario: hosted pre-commit and raw gitleaks scans stay within the CI diff scope

- GIVEN a hosted GitHub or GitLab proof-lane job runs pre-commit or raw gitleaks validation
- WHEN the job resolves the provider base/head refs for the current branch, merge request, or pull
  request
- THEN the pre-commit lane MUST build a changed-files manifest from that diff and use the scoped
  fast pre-commit entrypoint instead of a whole-repository run
- AND the raw gitleaks lane MUST scan only the resolved commit range, falling back to the current
  commit when the base ref is unavailable in the checkout
- AND those lanes MUST NOT fail only because of unrelated whole-repository baseline debt outside
  the resolved diff scope

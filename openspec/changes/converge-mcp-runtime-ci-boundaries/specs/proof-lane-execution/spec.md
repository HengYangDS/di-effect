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

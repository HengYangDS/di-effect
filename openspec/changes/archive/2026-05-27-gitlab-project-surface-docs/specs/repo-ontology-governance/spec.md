# Delta for repo-ontology-governance

---

## ADDED Requirements

### Requirement: Repo Root Layout Requires Provider Project Surfaces

The repo-root layout contract MUST distinguish allowed root entries from provider-discovered project
surface files that are required for repository hosting and contributor navigation.

#### Scenario: required project surfaces fail closed when absent

- GIVEN `.config/tooling/repo/repo_root_layout.toml` declares required project surface files
- WHEN `di-effect repo check layout repo-root` evaluates git-visible root layout
- THEN missing required project surface files MUST be reported as repo-root layout issues
- AND the required project surface list MUST remain a subset of allowed root files

#### Scenario: root project surfaces stay in existing root groups

- GIVEN required project surface files are declared
- WHEN repo-root layout policy is parsed
- THEN those files MUST still be covered by the existing root group inventory
- AND the repository MUST NOT add a second project-surface registry for the same root-file set

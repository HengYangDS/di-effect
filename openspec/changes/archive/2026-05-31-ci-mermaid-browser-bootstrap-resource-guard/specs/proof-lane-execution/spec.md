# Proof Lane Execution Specification Delta

## ADDED Requirements

### Requirement: Hosted GitLab Mermaid Browser Bootstrap Is Resource-Bounded

Hosted GitLab Mermaid browser bootstrap MUST preserve changed-only proof selection while avoiding
mandatory full desktop Chromium installation when a smaller headless Chromium package can satisfy
Mermaid render checks.

#### Scenario: shallow diff base is recovered before fail-closed browser proof

- GIVEN a hosted GitLab push pipeline has `CI_COMMIT_BEFORE_SHA`
- AND the checkout does not contain that base commit
- WHEN the Mermaid browser bootstrap decides whether Mermaid render is selected
- THEN it MUST attempt a bounded shallow fetch for the missing base
- AND it MUST use the recovered base for changed-path selection when the fetch succeeds
- AND it MUST fall back to fail-closed browser proof only when the base remains unavailable or the
  diff cannot be computed

#### Scenario: headless Chromium shell is preferred for hosted browser proof

- GIVEN hosted Mermaid render proof requires a Chromium-compatible browser
- AND no compatible browser already exists on `PATH`
- WHEN the hosted GitLab bootstrap installs a browser package
- THEN it MUST prefer a headless Chromium shell package before the full Chromium package
- AND the package list MUST remain configurable for runner-specific package availability
- AND package installation MUST use retryable package-manager calls

#### Scenario: unrelated fast diffs skip browser bootstrap

- GIVEN a fast hosted GitLab proof has a usable diff base
- AND changed paths do not touch CI/Mermaid runtime surfaces
- AND changed Markdown files do not contain Mermaid fences
- WHEN the Mermaid browser bootstrap runs
- THEN it MUST skip browser installation
- AND it MUST print that Mermaid render is not selected for the diff

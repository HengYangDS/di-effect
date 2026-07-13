# Delta for runtime-readiness

---

## RENAMED Requirements

### Requirement: Canonical Node Runtime Selection Has No Project Selector

- FROM: Canonical Node Runtime Selection Follows The Root Contract
- TO: Canonical Node Runtime Selection Has No Project Selector

The repository MUST not contain a root `.node-version` selector. Node 26 is the minimum project
runtime declared by LikeC4 root package and lock metadata, GitHub hosted CI setup steps, and the
GitLab bootstrap default. GitLab bootstrap anchors MUST remain version-neutral.

#### Scenario: Node 26 contract aligns package and CI projections without a selector

- FROM Scenario: Node 26 selector aligns package and CI projections
- TO Scenario: Node 26 contract aligns package and CI projections without a selector

- GIVEN the repository has no root `.node-version` file
- WHEN runtime contract validation reads LikeC4 metadata and hosted CI surfaces
- THEN `tools/likec4/package.json` and its lock-root metadata MUST require `>=26`
- AND each GitHub setup step MUST explicitly select Node `26`
- AND the GitLab bootstrap default MUST be Node `26`
- AND the hosted GitLab template and generated `.gitlab-ci.yml` MUST use the same neutral Node
  bootstrap anchor
- AND no active Node 24-labelled selector, bootstrap anchor, or `.node-version` reference MAY
  remain in those surfaces

#### Scenario: Node 26 executes LikeC4 architecture generation

- GIVEN Homebrew supplies the global Node 26 execution owner
- AND the tracked LikeC4 runtime state is installed
- WHEN LikeC4 generates Mermaid from `tools/likec4/models`
- THEN the command MUST complete under Node 26
- AND it MUST produce Mermaid artifacts without changing tracked source files

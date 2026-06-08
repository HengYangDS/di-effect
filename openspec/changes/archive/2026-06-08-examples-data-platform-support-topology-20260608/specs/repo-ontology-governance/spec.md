# Delta for repo-ontology-governance

---

## ADDED Requirements

### Requirement: Data-Platform Example Support Packages Stay Private

The repository examples tree MUST keep data-platform leaf support packages private unless they are
cataloged public entrypoint groups or approved fixture roots.

#### Scenario: data-platform support packages stay private inside semantic leaves

- GIVEN a maintainer changes tracked Python files under `examples/data_platform/<leaf>/`
- WHEN a directory below the leaf is not a public catalog entrypoint group and not an approved
  fixture root
- THEN the support directory MUST use a private underscore-prefixed package name
- AND public data-platform lookup MUST continue resolving through cataloged entrypoint modules
- AND feature-store support code MUST NOT use non-private `model`, `runtime`, or `workflow` package
  names as public topology

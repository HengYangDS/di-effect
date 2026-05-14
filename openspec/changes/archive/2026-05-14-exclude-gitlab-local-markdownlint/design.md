# Design: Exclude GitLab Local Markdownlint Runtime

---

## Context

GitLab local emulation writes build, cache, output, and expanded pipeline files under
`.gitlab-ci-local/`. The repository already treats this root as host-local runtime state for changed
scope and root-layout policy, but markdownlint's repository-wide glob did not ignore it.

When a developer runs docs checks after local CI emulation, markdownlint can therefore scan
generated Docker build copies and third-party package README files. Those files are not
repository-authored documentation and their lint findings obscure real docs warnings.

## Approach

Add `.gitlab-ci-local/**` to both default and strict markdownlint config ignores. Keep the rule in
configuration rather than command code so all markdownlint entrypoints share the same scope.

Add a focused config regression test that parses both tracked markdownlint YAML configs and asserts
the local GitLab runtime root remains ignored.

## Tradeoffs

- The exclusion is root-specific and does not relax linting for tracked docs, OpenSpec, or package
  documentation.
- Keeping the behavior in config means the fix applies to direct markdownlint runs that use the
  canonical configs as well as `di-effect docs check run`.

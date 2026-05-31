# Delta for document-lifecycle

---

## MODIFIED Requirements

### Requirement: CLI Inventory Sync Preserves Authored Content

Generated CLI inventory synchronization MUST update only the designated generated block in the
runbook surface, and governed Markdown surfaces MUST avoid dead Markdown links for non-tracked local
or runtime paths while preserving semantic visible link labels, configured authority-target labels,
and semantic reference keys across live records.

#### Scenario: governed docs render non-tracked local and runtime paths as literals

- GIVEN a governed document mentions a local-only `.ai/...` path or a runtime artifact path under
  `var/`
- AND the repository does not track a live target at that location
- WHEN maintainers normalize the document
- THEN the path MUST be rendered as a literal code reference instead of a Markdown link
- AND tracked repository targets MAY remain Markdown links

#### Scenario: semantic link labels identify reference roles

- GIVEN a tracked Markdown document uses a reference-style or inline Markdown link to point at a
  code module, proof, decision, registry, schema, runbook, evidence artifact, workflow surface,
  external target, resource, or supporting document
- WHEN documentation content checks scan that document
- THEN the visible link label MUST identify the target role or concrete target identity
- AND generic labels such as `source` or `reference` MUST NOT be accepted as the visible link label
- AND documentation normalizers MUST NOT generate new `source` or `reference` link labels when
  rewriting long links
- AND when no semantic role applies, documentation normalizers MUST use concrete target identity
  rather than a generic fallback label

#### Scenario: configured authority targets use canonical visible labels

- GIVEN the native Markdown policy declares canonical visible labels for a tracked authority target
- AND a live governed Markdown document inside the configured canonical-target scope links to that
  target with an inline or reference-style link
- WHEN `di-effect docs check content reference-labels` evaluates the document
- THEN the checker MUST report visible labels that are not accepted for that target
- AND the diagnostic MUST name the resolved target path and the preferred canonical label
- AND the canonical target label scope and label rows MUST come from
  `.config/tooling/repo/doc_native_markdown.toml`

#### Scenario: semantic reference label checks skip archived records

- GIVEN a tracked Markdown document lives under an `archive` path segment
- WHEN documentation content checks scan semantic reference labels
- THEN the checker MUST skip that archived document
- AND historical `source` link labels in archived records MUST NOT require rewrite
- AND live documentation surfaces outside archive paths MUST remain governed by semantic link-label
  validation

#### Scenario: default semantic reference label scan covers live governed Markdown

- GIVEN a live governed Markdown document exists under docs, rules, skills, OpenSpec specs, an
  active OpenSpec change, or a root agent entrypoint
- AND that live document uses a generic visible link label such as `source` or `reference`
- WHEN `di-effect docs check content reference-labels` runs without explicit path arguments
- THEN the checker MUST report the generic link label
- AND the default scan MUST use the existing repo Markdown path scanner and fingerprint cache rather
  than adding a second OpenSpec-specific checker

#### Scenario: semantic reference label policy is machine-owned

- GIVEN the repository validates semantic Markdown reference labels
- WHEN `di-effect docs check content reference-labels` evaluates live governed Markdown
- THEN the checker MUST load disallowed generic labels, canonical target label scope, and canonical
  target label rows from the tracked native Markdown policy
- AND diagnostics SHOULD derive suggested semantic role labels from that same policy
- AND cache fingerprints MUST include the policy file so policy-only changes rerun the check
- AND the checker MUST NOT introduce a separate reference-label policy file or second rules engine

#### Scenario: agent guide contract reuses semantic link-label policy

- GIVEN a live rules or agent entrypoint document loaded by `di-effect control-plane check guide`
- AND the document uses a visible Markdown link label that the native Markdown policy classifies as
  generic, such as `source` or `reference`
- WHEN the agent guide contract check evaluates the document
- THEN it MUST report the generic link label as a rule-interface issue
- AND it MUST derive the disallowed labels from `.config/tooling/repo/doc_native_markdown.toml`
- AND it MUST reuse the existing semantic reference-label validation runtime rather than adding a
  second rules-specific parser

#### Scenario: active repository surfaces use semantic reference keys

- GIVEN a live Markdown document is an active repository entrypoint, top-level subsystem README,
  live OpenSpec spec, active OpenSpec change document, or tracked skill Markdown file
- AND that document uses reference-style Markdown links or definitions
- WHEN `di-effect docs check content reference-labels` evaluates the document
- THEN generic ordinal keys such as `[ref-1]` MUST be reported before merge
- AND every accepted reference key MUST use the native Markdown policy prefix taxonomy as
  `<prefix>-<meaning>`
- AND the scope, disallowed key patterns, allowed prefixes, and archive exclusions MUST come from
  `.config/tooling/repo/doc_native_markdown.toml`
- AND archived OpenSpec changes or archived historical documents MUST remain excluded from this
  active-surface rule

#### Scenario: package and tool READMEs use semantic reference keys

- GIVEN a live package README under `packages/*/README.md` or a live tool README under
  `tools/**/*.md`
- AND the file uses reference-style Markdown links or definitions
- WHEN `di-effect docs check content reference-labels` evaluates the document
- THEN generic ordinal keys such as `[ref-1]` MUST be reported before merge
- AND accepted keys MUST use the native Markdown policy prefix taxonomy as `<prefix>-<meaning>`
- AND visible link labels such as `source` or `reference` MUST still be rejected when they hide the
  target role
- AND archived historical documents MUST remain outside this live README rule

#### Scenario: semantic reference label checks can audit archived records explicitly

- GIVEN a tracked Markdown document lives under an `archive` path segment
- AND a maintainer intentionally includes that archive path in a reference-label cleanup
- WHEN `di-effect docs check content reference-labels --include-archive <path>` runs
- THEN the checker MUST evaluate semantic visible link labels for that archived path
- AND it MUST report generic labels such as `source` or `reference`
- BUT default reference-label scans without `--include-archive` MUST continue to skip archived
  records

#### Scenario: generic provenance prefixes do not replace semantic link roles

- GIVEN a live governed Markdown document labels a linked or path-like target with a generic
  provenance prefix such as `source:` or `reference:`
- WHEN `di-effect docs check content reference-labels` evaluates that document
- THEN the checker MUST report the generic provenance label before merge
- AND the checker MUST derive the disallowed prefix labels from
  `.config/tooling/repo/doc_native_markdown.toml`
- AND ordinary prose that uses the same word without labeling a linked or path-like target MUST NOT
  be reported
- AND archived Markdown records MUST remain excluded unless explicitly included

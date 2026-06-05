# Proposal: Python 3.14 Docstring Parser Compatibility

---

## Why

The hosted Python 3.14 portability lane exposed that the latest locked tooling installs both
`docstring-parser` and `docstring-parser-fork`, which share the same `docstring_parser` import
package. Under that mixed surface, upstream pydoclint can import fork-only symbols such as
`ATTR_KEYWORDS` before the repo-owned compatibility adapter has prepared `docstring_parser.common`.

The failure appeared through command-plane help execution, so the compatibility boundary needs to be
available to Cyclopts delegated help paths as well as the focused pydoclint wrapper.

---

## What Changes

In scope:

- Move the docstring-parser compatibility adapter to a shared package-owned module.
- Install that adapter before invoking Cyclopts apps through the command-plane runtime helper.
- Keep pydoclint using the same adapter before importing upstream pydoclint modules.
- Preserve the no-global-startup-patch boundary.

Out of scope:

- Pinning back the upgraded stable tooling set.
- Changing public command paths, options, or CLI framework authority.
- Adding import forwarding shells or dependency alias modules.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `runtime-readiness`: subject=python314-docstring-parser-compatibility; reuse=extend;
  change=Require command-plane Cyclopts help execution and pydoclint wrappers to install the shared
  docstring-parser compatibility boundary before importing parser-dependent tooling under the hosted
  Python 3.14 portability lane; facet:lifecycle=validation; facet:surface=cli;
  facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `di_effect_tooling.cli.runtime_support.frameworks.cyclopts`
  - `di_effect_tooling.python.docstring_parser.runtime`
  - `di_effect_tooling.python.cli.pydoclint`
  - `di_effect_tooling.python.pydoclint.runner`
  - `di_effect_tooling.repo.runtime.checks.cli.dev_toolchain`
  - Focused pydoclint compatibility tests
  - Focused Cyclopts runtime tests

- Interfaces, migrations, or operational risks:

  - Public CLI commands remain unchanged.
  - The adapter is installed only inside repo-owned command execution paths, not global Python
    startup.

# Proposal: Normalize OpenSpec Archive Markdown

---

## Why

The official OpenSpec archive flow can create archive README text that violates this repository's
strict Markdown line-break policy. The failure then appears during hosted docs CI after archive
closeout, after the archive lifecycle itself already succeeded.

That creates avoidable back-and-forth: agents correctly use the official archive command, but a
repo-specific formatting invariant is discovered only after remote publication.

---

## What Changes

In scope:

- Keep official `openspec archive` as the lifecycle authority.
- Capture the archive directory set before invoking the official CLI.
- After a successful archive, normalize Markdown line breaks only in newly created archive
  directories.
- Run the existing live-spec diff guard after that normalization.
- Add focused tests for the wrapper behavior.

Out of scope:

- Changing official OpenSpec lifecycle semantics.
- Normalizing historical archive folders.
- Changing docs CI policy or Markdown line-length rules.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `change-lifecycle`: subject=official-archive-closeout; reuse=reuse; change=repo-local official
  archive wrapper normalizes newly generated archive Markdown before post-archive guards while
  leaving official archive semantics primary; facet:lifecycle=archive; facet:execution=host

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/openspec/cli/official.py`
  - `tests/unit/di_effect_tooling/openspec/cli/test_official.py`
  - `openspec/specs/change-lifecycle/spec.md`

- Interfaces, migrations, or operational risks:

  - Successful archive invocations may now rewrite Markdown under the new archive directory before
    live-spec guard output.
  - Existing archives are intentionally untouched.

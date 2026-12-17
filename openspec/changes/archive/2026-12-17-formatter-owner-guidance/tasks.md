# Tasks

## 1. The formatter paragraph

- [x] 1.1 Rewrite the formatter paragraph in `CONTRIBUTING.md` to state beta.16 behaviour and remove
      the manual Prettier command. Done when the paragraph says a Change's own files are checked by
      `ethos lane format --check` and a `source_format_other_owner` refusal names the carrier
      owner's check.

## 2. The check list and the checks

- [x] 2.1 Rewrite the pre-archive format check item in `CONTRIBUTING.md` to include the Change's
      own files and name `.openspec.yaml` as the path that keeps another owner. Done when the item
      reads so.
- [x] 2.2 Run `ethos lane format --check` on `CONTRIBUTING.md`, the Markdown and configuration
      checks, and `openspec validate --strict`. Done when all pass.

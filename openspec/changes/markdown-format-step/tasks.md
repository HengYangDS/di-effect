# Tasks

## 1. The text

- [ ] 1.1 In `CONTRIBUTING.md`, state beside the formatter paragraph that `ethos lane format` does not
      cover a path under an active Change, and name the Prettier invocation with the repository's
      configuration and ignore files for those. Done when both files of this Change pass that
      invocation.
- [ ] 1.2 Replace the pre-archive step's `ethos lane format --check` line for the Change's own files
      with that invocation. Done when the step names a command whose `--check` reports drift rather
      than refusing.

## 2. Verification

- [ ] 2.1 Run `openspec validate markdown-format-step --strict` and check the edited file with the
      Prettier invocation the step names. Done when neither reports a finding.

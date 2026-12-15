# Tasks: Wrap the Repository's Markdown at 100 Columns

## 1. The sweep

- [x] 1.1 Rewrap every governed Markdown file at 100 columns with Prettier's prose reflow; done when
      `prettier --check` under the declared settings passes on all of them.
- [x] 1.2 Prove the words did not change; done when every file's whitespace-normalized token
      sequence matches its version at the base.
- [x] 1.3 Count the lines still over 100 columns and name their kinds; done when the count and the
      kinds are recorded in the design.
- [x] 1.4 Make the spec acceptance reader join a wrapped `- Acceptance:` item; done when
      `tests/unit/repository/test_spec_acceptance.py` passes on the wrapped specs.

## 2. Verification

- [x] 2.1 Run the document gates and the full proof; done when they pass.

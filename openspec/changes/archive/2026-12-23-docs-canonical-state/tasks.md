# Tasks

## 1. Repair the state lines

- [x] 1.1 Preview `ethos lane repair-paradigm` and check the plan: 65 edits, all `document-state-departed`, one `state` line each under `docs/`. Done when the counts and transition values match.
- [x] 1.2 Prewrite the planned paths with this Change and write the 62 lines whose pages do not name `pip`, each as the plan's diff holds. Done when the 62 pages carry `state: canonical`.
- [x] 1.3 After the owner chose ordinary edit for the three release-notes pages too, prewrite those three paths and write their `state` lines the same way, without declaring `pip`. Done when the three pages carry `state: canonical` and a second preview reports nothing to repair.
- [x] 1.4 Check the diff against the base: 65 files, one line removed and one added each, only the `state` line. Done when the diff shows it.
- [x] 1.5 Read the 17 `experimental` pages and the one `planned` page and name any page whose only expression of an unsettled status was the front matter value. Done when the list is reported to the owner.

## 2. Check the change

- [x] 2.1 Run the repository tests, the paradigm check and the Markdown, configuration and format checks. Done when the tests and the other checks pass, and the paradigm preview reports no repairable gap and the 376 report-only findings remain.

## ADDED Requirements

### Requirement: Package Data Layout Rejects Forbidden Module Directories

Package data-layout checks MUST reject tracked forbidden non-package directory names under package
module roots while preserving existing package-root release-history constraints.

#### Scenario: tracked forbidden module directory is reported

- GIVEN the package data-layout policy declares forbidden directory names
- AND a tracked file exists below a forbidden non-package directory under a package module root
- WHEN package data-layout issues are collected
- THEN the check MUST report the forbidden directory
- AND other applicable package payload findings MAY still be reported

#### Scenario: Python package directories may use the same name

- GIVEN a forbidden directory name also appears as a Python package directory with tracked
  `__init__.py`
- WHEN package data-layout issues are collected
- THEN the check MUST NOT report that Python package directory as forbidden

#### Scenario: untracked forbidden module directory is ignored

- GIVEN a forbidden directory exists only as untracked local state
- WHEN package data-layout issues are collected against tracked paths
- THEN the check MUST NOT report that directory

#### Scenario: release-history root-file constraints remain authoritative

- GIVEN the retained design-prep variant removed package-root release-history forbidden-file fields
- WHEN the package data-layout policy is absorbed
- THEN current `forbidden_root_files` and `forbidden_root_file_stems` constraints MUST remain
  tracked and executable

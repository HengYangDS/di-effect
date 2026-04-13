# Documentation System Next Steps Roadmap

- **Status**: Planning
- **Last Updated**: 2026-03-01
- **Reference map**: [SSOT Index](README.md)
- **Current State**: Phase 1-9 complete, production ready
- **Version**: 1.1
- **Back**: [DI+Effect Framework - SSOT Design Documentation](README.md)

## Summary

The documentation system is production-ready with validated automation. This roadmap focuses on
finishing commits, integrating checks into CI/CD, and establishing ongoing maintenance routines.

______________________________________________________________________

## Completed Work (Phases 1-9)

| Phase | Focus Area                            | Result   |
| ----- | ------------------------------------- | -------- |
| 1-2   | Foundation and audit                  | Complete |
| 3     | Document splitting (fidelity/clarity) | Complete |
| 4     | Registry and polish                   | Complete |
| 5     | Automation tools                      | Complete |
| 6     | Final optimization                    | Complete |
| 7     | Final sign-off                        | Complete |
| 8     | Cross-project review                  | Complete |
| 9     | Format validation                     | Complete |

Key outcomes:

- 415 documents audited
- Link and format tooling operational
- Registry and metadata coverage validated

______________________________________________________________________

## Immediate Next Steps (Week 1-2)

### Priority 1: Commit Remaining Work

Uncommitted changes: 91 files (49 markdown files).

Recommended commit strategy:

```bash
# Commit 1: Configuration updates
git add .config/ .gitattributes justfile tox.ini .config/requirements/requirements-dev.txt
git commit -m "chore: Clean up configuration and remove obsolete paths"

# Commit 2: SSOT documentation updates
git add docs/
git commit -m "docs: Update SSOT documentation with improvements"

# Commit 3: Research documentation updates
git add docs/studies/
git commit -m "docs: Update research docs with cross-reference fixes"

# Commit 4: Root documentation updates
git add README.md onboarding/contributing.md docs/onboarding/contributing.md
git commit -m "docs: Update root documentation and contributing guides"

# Commit 5: Source code documentation
git add packages/ tests/ scripts/
git commit -m "docs: Update inline documentation and docstrings"
```

Alternate option: review and commit by domain with independent tests per commit.

### Priority 2: CI/CD Integration

Goal: integrate documentation checks into pre-commit and CI.

Tasks:

1. Add doc checks to `.pre-commit-config.yaml` (doc links and size).
1. Ensure GitHub Actions workflow validates links, size, and metrics.

### Priority 3: Documentation Style Guide

Deliverable: [`docs/guides/reference/documentation-style-guide.md`](../guides/reference/documentation-style-guide.md)
covering:

- Heading hierarchy standards
- List indentation rules (2-space standard)
- Code block language tags
- Table formatting guidelines
- Chinese-English spacing rules
- Mermaid diagram best practices

______________________________________________________________________

## Short-Term Improvements (Month 1)

### Address Non-Critical Format Issues

Heading level jumps (157 instances):

- Priority: Low
- Effort: Medium
- Impact: Improved accessibility and outline structure

Approach:

- Add missing H2 levels between H1 and H3
- Address incrementally as documents are edited

Example fix:

```markdown
# Main Heading

### Subsection    # Before (jumps to H3)

# Main Heading

## Section         # After (proper H2)

### Subsection
```

### Standardize List Indentation

List indentation (82 instances):

- Priority: Low
- Effort: Low
- Impact: Visual consistency

Approach:

- Standardize on 2-space indentation
- Automate with formatting tools
- Enforce via EditorConfig

EditorConfig addition:

```ini
[*.md]
indent_size = 2
```

### Improve Date Field Coverage

Current: 77.4% date coverage. Target: 90%+.

Approach:

- Add "Last Updated" to documents without dates
- Prioritize high-traffic documents
- Update dates when making substantial edits

______________________________________________________________________

## Medium-Term Enhancements (Quarter 1)

Moved to `Next Steps Roadmap Appendix`.

______________________________________________________________________

## Long-Term Vision (Quarter 2-4)

Moved to `Next Steps Roadmap Appendix`.

______________________________________________________________________

## Optional Enhancements

Moved to `Next Steps Roadmap Appendix`.

______________________________________________________________________

## Success Metrics

Documentation quality:

- Link health: maintain 100%
- Size compliance: maintain 80%+
- Date coverage: improve to 90%+
- Format issues: reduce by 50%

User engagement:

- Page views: track growth
- Search success: >80% answers found
- Time to answer: \<2 minutes
- User satisfaction: >4.5/5

Team velocity:

- Update frequency: weekly
- PR merge time: \<24 hours
- Issue resolution: \<1 week
- Automation coverage: 100%

______________________________________________________________________

## Risk Assessment

High priority:

- Uncommitted changes conflict

  - Risk: merge conflicts when committing
  - Mitigation: commit in logical groups, test each group

- Documentation drift

  - Risk: docs become outdated as code changes
  - Mitigation: CI checks, automation, ownership

- Contributor friction

  - Risk: contributors avoid updating docs
  - Mitigation: clear guidelines and tooling

Medium priority:

- Tool maintenance

  - Risk: custom scripts need updates
  - Mitigation: tests and documentation

- Search quality

  - Risk: poor search results
  - Mitigation: analytics review and tuning

- Performance

  - Risk: large doc site becomes slow
  - Mitigation: optimize assets and use CDN

______________________________________________________________________

## Resource Requirements

Time investment:

- Immediate (Week 1-2): 4-8 hours for commits, 2-4 hours for CI integration, 2-3 hours for style
  guide
- Short term (Month 1): 8-12 hours for format cleanup, 4-6 hours for date coverage, 2-4 hours for
  validation
- Medium term (Quarter 1): 16-24 hours for portal setup, 8-12 hours for versioning, 12-16 hours for
  API docs

Skills required:

- Current team: Markdown authoring, Git workflow, Python scripting, basic CI/CD
- Additional expertise may be needed: Sphinx theme customization, advanced search configuration,
  i18n, analytics integration

______________________________________________________________________

## Decision Points

| Decision              | Options                          | Recommendation                     | Deadline       |
| --------------------- | -------------------------------- | ---------------------------------- | -------------- |
| Commit strategy       | All at once vs. selective        | Selective commits by domain        | End of week    |
| CI/CD integration     | Pre-commit only vs. full CI/CD   | Both (pre-commit + GitHub Actions) | End of month   |
| Documentation portal  | Sphinx vs. MkDocs vs. Docusaurus | Continue with Sphinx               | End of quarter |
| Format issue priority | Fix all now vs. gradual          | Gradual as docs are edited         | Ongoing        |

______________________________________________________________________

## Next Actions

This week:

1. Review roadmap with team
1. Decide commit strategy
1. Begin selective commits
1. Document commit process

Next week:

1. Complete all commits
1. Add pre-commit hooks
1. Create style guide
1. Test CI integration

This month:

1. Set up GitHub Actions
1. Begin format cleanup
1. Improve date coverage
1. Review and iterate

______________________________________________________________________

## Questions for Discussion

1. Commit strategy: all at once or selective?
1. Format issues: fix now or gradually?
1. CI integration: which checks to enforce?
1. Style guide: strict or flexible?
1. Documentation portal: deploy timeline?
1. Versioning: when to start?
1. API docs: when to auto-generate?
1. i18n: is internationalization required?

______________________________________________________________________

## Conclusion

The documentation system is production-ready with a solid foundation. Next focus areas:

1. Commit remaining changes
1. Integrate checks into CI/CD
1. Create and enforce a documentation style guide
1. Plan portal deployment milestones

Status: ready to proceed with the next phase.

______________________________________________________________________

## Change Log

| Version | Date       | Summary                               |
| ------- | ---------- | ------------------------------------- |
| 1.1     | 2026-02-21 | Normalize structure and remove emojis |
| 1.0     | 2026-02-20 | Initial roadmap creation              |

Prepared by: Documentation Optimization Team. Review by: Architecture Committee. Approval: pending.

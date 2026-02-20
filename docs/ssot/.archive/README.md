# SSOT Archive

- **Status**: Active
- **Last Updated**: 2026-02-20
- **Reference map**: [../guides/data-platform/00_INTRO/02_OVERVIEW.md](../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

This directory contains historical documentation that has been superseded by more current versions.

---

## Purpose

Documents here are preserved for historical reference but are not part of the active documentation set.
They represent intermediate states during the documentation optimization process (Phases 1-9).

---

## Archive Structure

### `/phase-reports/`

Intermediate phase summaries and analysis reports that have been consolidated into:
- `00_PROGRESS_SUMMARY.md` (comprehensive phase-by-phase summary)
- `00_AUDIT_REPORT.md` (final audit state)

**Archived Documents**:
1. `00_PHASE5_OPTIMIZATION_SUMMARY.md` - Phase 5 specific summary (now in PROGRESS_SUMMARY)
2. `00_PHASE6_FINAL_SUMMARY.md` - Phase 6 specific summary (now in PROGRESS_SUMMARY)
3. `00_OPTIMIZATION_COMPLETE.md` - Phase 1-7 completion report (superseded by PROGRESS_SUMMARY)
4. `00_COMPREHENSIVE_DOCUMENTATION_REVIEW.md` - Initial review (superseded by AUDIT_REPORT)
5. `00_FORMAT_ANALYSIS_REPORT.md` - Format analysis (issues resolved in Phase 9)

---

## Current Active Documents

The current SSOT root contains only essential, actively-maintained documents:

- `00_HOW_TO_READ.md` - User guide for navigating SSOT
- `00_STRUCTURE.md` - SSOT structure overview
- `00_AUDIT_REPORT.md` - Final comprehensive audit (all phases)
- `00_PROGRESS_SUMMARY.md` - Complete phase 1-9 progress report
- `00_NEXT_STEPS_ROADMAP.md` - Future development roadmap
- `00_DEPLOYMENT_CHECKLIST.md` - ReadTheDocs deployment guide

---

## Why Archive?

**Rationale**: Reducing root-level clutter while preserving history

- **Fidelity**: Maintain complete historical record
- **Clarity**: Present clean, current documentation to users
- **Elegance**: Remove redundancy, keep essential documents only

---

## Access

These documents remain in git history and can be referenced if needed:
- View in git: `git log --follow -- docs/ssot/.archive/phase-reports/<filename>`
- Restore if needed: `git mv docs/ssot/.archive/phase-reports/<file> docs/ssot/`

---

## Archive Metadata

- **Date Archived**: 2026-02-20
- **Reason**: Consolidation of phase reports into unified summaries
- **Impact**: No information loss, improved navigation

# Examples Format Recommendation

**Date**: 2026-02-21
**Status**: Proposal
**Decision**: Hybrid Approach (Python + Jupyter)

---

## TL;DR

**Keep Python files as primary, add Jupyter notebooks for interactive learning.**

```
examples/     ← Source of truth (tested, importable)
notebooks/    ← Learning supplement (interactive, visual)
```

---

## Decision

### Chosen Approach: Hybrid

**Primary**: Python files in `examples/`
- All 49 existing examples remain
- Tested in CI/CD
- Git-friendly
- Production-ready reference

**Secondary**: Jupyter notebooks in `notebooks/`
- Interactive tutorials
- Hands-on workshops
- Rich visualizations
- Learning-focused

### Rationale

1. **Serves multiple audiences**:
   - Beginners: Jupyter notebooks for guided learning
   - Experienced users: Python files for quick reference
   - Workshop attendees: Interactive notebooks

2. **Low risk**: Additive, not replacement
   - Python examples continue as before
   - Notebooks are optional enhancement
   - Can abandon if not useful

3. **Leverages strengths**:
   - Python: Testability, version control
   - Jupyter: Interactivity, visualization

---

## Implementation Plan

### Phase 1: Proof of Concept ✅ COMPLETE

**Status**: Done
**Files**:
- `notebooks/quickstart/01_hello_di.ipynb` - Interactive DI intro
- `notebooks/README.md` - Setup and usage guide
- `docs/examples_format_recommendation.md` - This document
- `var/analysis/jupyter_vs_python_analysis.md` - Full analysis

**Next**: Get user feedback on POC

### Phase 2: Evaluate (3 months)

**Success Criteria**:
- Positive user feedback (GitHub issues/discussions)
- Notebook opens > 100/month (if analytics available)
- At least 2 community contributions

**Decision Point**:
- ✅ Proceed: Add 3-4 more notebooks (quickstart series)
- ❌ Abandon: Remove notebook, document why

### Phase 3: Expand (If successful)

Add notebooks for:
- Result error handling
- First pipeline
- Advanced patterns
- Quant-specific workflows

---

## Alternatives Considered

### A. Pure Python (Status Quo)
**Pros**: Simple, tested, git-friendly
**Cons**: Not interactive, harder for beginners
**Verdict**: Keep as primary

### B. Pure Jupyter
**Pros**: Interactive, visual
**Cons**: Hard to test, git issues, maintenance burden
**Verdict**: Too risky as sole format

### C. Hybrid (Python + Jupyter) ← **CHOSEN**
**Pros**: Best of both worlds
**Cons**: Slight maintenance overhead
**Verdict**: Low risk, high potential value

### D. Markdown with Code Blocks
**Pros**: Git-friendly, simple
**Cons**: Not executable, limited interactivity
**Verdict**: Good for docs, not examples

---

## Guidelines

### Python Examples (`examples/`)

**Must Have**:
- ✅ Complete runnable script
- ✅ Tested in CI/CD
- ✅ Clear docstrings
- ✅ Executable via `python -m`
- ✅ Importable by other code

**Good Practices**:
- Keep under 300 lines (split if larger)
- Use `if __name__ == '__main__':`
- Print clear output
- Include "Key Takeaways" section

### Jupyter Notebooks (`notebooks/`)

**Must Have**:
- ✅ Clear learning objectives
- ✅ Progressive cell-by-cell structure
- ✅ Markdown explanations between code
- ✅ Exercises with solutions
- ✅ Links to related content

**Good Practices**:
- 20-40 cells max
- Each cell < 20 lines
- Test all cells execute
- Strip outputs before commit
- Link to Python reference

---

## Technical Setup

### For Users

**Python examples** (no setup):
```bash
python -m examples.foundations.injector_basics
```

**Jupyter notebooks** (optional):
```bash
pip install jupyter
jupyter notebook --notebook-dir=notebooks
```

### For Contributors

**Strip notebook outputs**:
```bash
pip install nbstripout
nbstripout --install
```

**Test notebooks**:
```bash
pytest tests/integration/test_notebooks.py
```

---

## Success Metrics

### Quantitative
- Notebook views/opens
- Completion rate (if analytics available)
- Community contributions

### Qualitative
- User feedback (issues/discussions)
- Workshop effectiveness
- Onboarding time reduction

---

## Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|-----------|
| Maintenance burden | Medium | Python is source of truth, notebooks import from it |
| Low adoption | Low | Remove notebooks if not useful |
| Git pollution | Low | Use nbstripout to strip outputs |
| Sync issues | Medium | Automated testing of notebooks |

---

## Open Questions

1. **Should we add optional dependencies?**
   ```toml
   [project.optional-dependencies]
   notebooks = ["jupyter", "ipykernel"]
   ```
   → **Yes**, keeps main install lightweight

2. **Should notebooks be tested in CI?**
   → **Yes**, but as separate job (don't block main tests)

3. **Should we support Google Colab?**
   → **Yes**, add badges once notebooks proven useful

4. **Should we convert large examples (1942 lines) to notebooks?**
   → **Maybe**, wait for Phase 3

---

## References

- Full analysis: `var/analysis/jupyter_vs_python_analysis.md`
- POC notebook: `notebooks/quickstart/01_hello_di.ipynb`
- Notebook README: `notebooks/README.md`

---

## Approval

**Proposed By**: Claude (AI Assistant)
**Date**: 2026-02-21
**Status**: Awaiting user feedback on POC

**Next Steps**:
1. Review POC notebook
2. Get community feedback
3. Decide on Phase 2 (expand or abandon)

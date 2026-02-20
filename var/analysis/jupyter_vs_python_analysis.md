# Jupyter Notebooks vs Python Files for Examples - Analysis

**Date**: 2026-02-21
**Project**: di-effect
**Current State**: 49 Python files, 0 Jupyter notebooks

---

## Executive Summary

**Recommendation**: **Hybrid Approach** - Keep Python files as primary, add Jupyter notebooks for interactive learning.

**Rationale**:
- Python files: Better for CI/CD, testing, version control
- Jupyter notebooks: Better for interactive learning, experimentation, visualization

---

## Current State Analysis

### Existing Python Examples Structure

```
examples/
├── foundations/ (13 files)
│   ├── injector_*.py (5 files - DI patterns)
│   ├── result_*.py (2 files - Error handling)
│   ├── effect_*.py (2 files - Functional effects)
│   ├── computation_basics.py
│   ├── factory.py
│   ├── markers_advanced.py
│   └── lazy_dependencies.py
├── dsl_and_pipelines/ (4 files)
│   ├── pipeline_hello_world.py ⭐ NEW
│   ├── pipeline_steps.py ⭐ NEW
│   ├── spec_plan_runner.py ⭐ NEW
│   └── pipeline.py
├── orchestration/ (8 files)
├── data_ingestion/ (4 files)
├── quant_scenarios/ (2 files, including 1942-line daily_factor_pipeline.py)
└── ... (8 categories total)
```

### Strengths of Current Python Files

✅ **Version Control**: Git diffs are clean and reviewable
✅ **CI/CD Integration**: Easy to test with pytest
✅ **IDE Support**: Full IntelliSense, refactoring, debugging
✅ **Runnable**: `python -m examples.foundations.injector_basics`
✅ **Importable**: Can be imported in other code
✅ **No Dependencies**: No Jupyter server required
✅ **Professional**: Standard for production libraries

### Weaknesses of Current Python Files

❌ **No Interactive Exploration**: Can't modify and re-run cells
❌ **No Inline Output**: Output not visible without running
❌ **No Rich Media**: No inline plots, diagrams, formatted tables
❌ **Linear**: Must run entire file, can't experiment with parts
❌ **Less Pedagogical**: No progressive disclosure of concepts

---

## Jupyter Notebooks Analysis

### Advantages for Learning

✅ **Interactive Experimentation**
- Modify code and see results immediately
- Try different parameters without full re-run
- Explore APIs incrementally

✅ **Rich Output**
- Inline visualizations (Mermaid diagrams rendered)
- Formatted tables for dependency graphs
- Color-coded output
- Embedded images/GIFs

✅ **Progressive Disclosure**
- Break complex examples into digestible cells
- Narrative flow with markdown between code
- Student can work through at their own pace

✅ **Annotation & Context**
- Rich markdown for explanations
- LaTeX for mathematical formulas
- Links to documentation

✅ **Shareable Results**
- NBViewer, Google Colab, Binder
- Results embedded in notebook
- No need to run to see output

### Disadvantages for Production

❌ **Version Control Issues**
- JSON format with metadata
- Outputs pollute diffs
- Merge conflicts difficult
- Cell execution order matters

❌ **Testing Complexity**
- Need nbconvert or papermill
- Harder to integrate with pytest
- Cell dependencies not explicit

❌ **Tooling Gaps**
- Pre-commit hooks more complex
- Linting requires special tools
- CI/CD needs Jupyter installed

❌ **Dependency Overhead**
- Requires jupyter, ipykernel
- Browser-based (not pure CLI)
- Additional ~100MB dependencies

❌ **Professional Perception**
- Less common for library examples
- Harder to use in automated pipelines

---

## Comparative Analysis by Use Case

### Use Case 1: Quick Start / Hello World
**Winner**: Python + Jupyter (Hybrid)

**Python file**:
```python
# examples/foundations/injector_basics.py
# ✅ Quick to run: python -m examples.foundations.injector_basics
# ✅ Shows complete workflow in ~100 lines
# ❌ Can't experiment without editing file
```

**Jupyter notebook**:
```python
# notebooks/quickstart.ipynb
# ✅ Interactive cell-by-cell execution
# ✅ Can modify and re-run immediately
# ✅ Rich output with colors and formatting
# ❌ Need Jupyter server running
```

**Recommendation**: Provide both. Python for "run and see", Jupyter for "learn and experiment".

---

### Use Case 2: Complex Patterns (e.g., Pipelines)
**Winner**: Jupyter (Interactive)

**Current**: `pipeline_steps.py` (226 lines)
- Shows 5 steps with dependencies
- Prints text DAG
- Runs 2 examples

**With Jupyter**:
```python
# Cell 1: Imports and setup
# Cell 2: Define step 1 (fetch_stock_price) + run alone
# Cell 3: Define step 2 (fetch_market_index) + run alone
# Cell 4: Define step 3 (calculate_pe_ratio) + run with deps
# Cell 5: Build full pipeline + visualize DAG (rendered)
# Cell 6: Run with AAPL
# Cell 7: Run with GOOGL
# Cell 8: Compare results in table
```

**Benefits**:
- Students can test each step independently
- Rendered Mermaid diagram inline
- Easy to modify symbol and re-run
- Compare results in formatted DataFrame

---

### Use Case 3: Integration Testing
**Winner**: Python (Testable)

**Current**: All examples tested in `test_examples_smoke.py`
```python
def test_pipeline_steps_execution():
    from examples.dsl_and_pipelines.pipeline_steps import build_analysis_pipeline
    spec = build_analysis_pipeline()
    result = runtime_module.run(spec, symbol='AAPL')
    assert result['symbol'] == 'AAPL'
```

**With Jupyter**: Would need nbconvert/papermill
- More complex setup
- Slower execution
- Harder to debug failures

**Recommendation**: Keep Python files for testing, Jupyter as supplement.

---

### Use Case 4: Large Examples (1942-line daily_factor_pipeline.py)
**Winner**: Jupyter (Navigable)

**Current Problem**:
- `daily_factor_pipeline.py` is 1942 lines
- Difficult to navigate
- Hard to understand flow
- Can't test sections independently

**With Jupyter**:
```markdown
# notebooks/quant/daily_factor_pipeline.ipynb

## Table of Contents
1. [Setup & Imports](#setup)
2. [CDC Event Processing](#cdc)
3. [PIT Zipper Construction](#pit)
4. [Factor Calculation](#factors)
5. [Quality Checks](#quality)
6. [Lineage Tracking](#lineage)

Each section is a separate cell block with:
- Explanation markdown
- Code cells (50-100 lines each)
- Example execution
- Visualization of results
```

**Benefits**:
- Jump to relevant section
- Test each section independently
- Understand flow progressively
- Inline visualizations of data transformations

---

## Hybrid Approach Recommendation

### Proposed Structure

```
di-effect/
├── examples/                    # Primary: Python files
│   ├── foundations/
│   │   ├── injector_basics.py         (✅ Tested, ✅ Importable)
│   │   ├── result_patterns.py         (✅ Tested, ✅ Importable)
│   │   └── ...
│   └── ...
├── notebooks/                   # Secondary: Jupyter notebooks
│   ├── quickstart/
│   │   ├── 01_hello_di.ipynb          (🎓 Interactive intro)
│   │   ├── 02_result_basics.ipynb     (🎓 Error handling)
│   │   └── 03_first_pipeline.ipynb    (🎓 Pipeline hello world)
│   ├── foundations/
│   │   ├── injector_deep_dive.ipynb   (🎓 All 5 injector patterns)
│   │   ├── result_patterns.ipynb      (🎓 Railway-oriented)
│   │   └── effect_patterns.ipynb      (🎓 Functional effects)
│   ├── advanced/
│   │   ├── pipeline_dsl.ipynb         (🎓 DSL deep dive)
│   │   ├── spec_plan_runner.ipynb     (🎓 Architecture)
│   │   └── provider_chains.ipynb      (🎓 Complex DI)
│   ├── workshops/
│   │   ├── build_your_pipeline.ipynb  (🎯 Hands-on workshop)
│   │   └── quant_factor_flow.ipynb    (🎯 Quant use case)
│   └── reference/
│       └── daily_factor_pipeline.ipynb (📚 Complete example)
└── docs/
    └── examples/
        ├── python_vs_jupyter.md        (📖 Guide)
        └── notebook_setup.md           (📖 Installation)
```

### Benefits of Hybrid Approach

1. **Best of Both Worlds**
   - Python: Production-ready, testable, versionable
   - Jupyter: Interactive, pedagogical, exploratory

2. **Clear Separation of Concerns**
   - Python: Reference implementation, tested code
   - Jupyter: Learning material, workshops, demos

3. **Multiple Learning Styles**
   - Quick learners: Python examples (fast, complete)
   - Hands-on learners: Jupyter notebooks (interactive)
   - Workshop attendees: Jupyter workbooks

4. **Gradual Adoption**
   - Start with a few key notebooks
   - Expand based on user feedback
   - Keep Python files as source of truth

---

## Implementation Priority

### Phase 1: High-Value Notebooks (4 notebooks)

1. **`notebooks/quickstart/01_hello_di.ipynb`**
   - Based on `injector_basics.py`
   - Interactive DI introduction
   - ~20 cells, 30 min completion time

2. **`notebooks/quickstart/03_first_pipeline.ipynb`**
   - Based on `pipeline_hello_world.py`
   - Build your first pipeline interactively
   - ~15 cells, 20 min completion time

3. **`notebooks/advanced/pipeline_dsl.ipynb`**
   - Combines `pipeline_steps.py` + `spec_plan_runner.py`
   - Complete DSL coverage with visualizations
   - ~40 cells, 60 min completion time

4. **`notebooks/workshops/build_your_pipeline.ipynb`**
   - Workshop format with TODOs
   - Students fill in code
   - Solutions in collapsed cells
   - ~30 cells, 90 min workshop

**Rationale**: Cover learning journey from zero to hero.

### Phase 2: Reference Notebooks (3 notebooks)

5. **`notebooks/reference/daily_factor_pipeline.ipynb`**
   - Break down 1942-line example
   - Section-by-section explanation
   - Inline visualizations

6. **`notebooks/foundations/injector_deep_dive.ipynb`**
   - All 5 injector patterns in one place
   - Side-by-side comparisons

7. **`notebooks/advanced/error_handling.ipynb`**
   - Result + Effect patterns combined
   - Error recovery strategies

### Phase 3: Expansion (As Needed)

- More workshop notebooks
- Domain-specific notebooks (quant, data eng)
- Video tutorial companion notebooks

---

## Technical Recommendations

### Jupyter Configuration

**Install dependencies**:
```toml
# pyproject.toml (optional group)
[project.optional-dependencies]
notebooks = [
    "jupyter>=1.0.0",
    "ipykernel>=6.0.0",
    "matplotlib>=3.5.0",
    "pandas>=1.3.0",
    "nbformat>=5.0.0",
]
```

**Setup scripts**:
```bash
# scripts/setup_notebooks.sh
pip install -e ".[notebooks]"
jupyter notebook --notebook-dir=notebooks
```

### Version Control

**`.gitattributes`**:
```
*.ipynb filter=nbstripout
```

**Install nbstripout**:
```bash
pip install nbstripout
nbstripout --install
```

This strips output before commit, keeping diffs clean.

### CI/CD Integration

**Test notebooks**:
```python
# tests/integration/test_notebooks.py
import nbformat
from nbconvert.preprocessors import ExecutePreprocessor

def test_notebook_execution(notebook_path):
    with open(notebook_path) as f:
        nb = nbformat.read(f, as_version=4)

    ep = ExecutePreprocessor(timeout=600)
    ep.preprocess(nb, {'metadata': {'path': 'notebooks/'}})
```

**GitHub Actions**:
```yaml
- name: Test Notebooks
  run: |
    pip install nbconvert
    pytest tests/integration/test_notebooks.py
```

### Rich Output

**Mermaid rendering** (already in spec_plan_runner.py):
```python
# In notebook cell:
from IPython.display import HTML
mermaid_html = f"""
<div class="mermaid">
{export_mermaid(spec)}
</div>
<script src="https://cdn.jsdelivr.net/npm/mermaid/dist/mermaid.min.js"></script>
"""
HTML(mermaid_html)
```

**Dependency graph visualization**:
```python
import networkx as nx
import matplotlib.pyplot as plt

G = nx.DiGraph()
for step in spec.steps:
    for dep in step.dependencies:
        G.add_edge(dep, step.name)

nx.draw(G, with_labels=True, node_color='lightblue', node_size=1500)
plt.show()
```

---

## Alternative Formats Considered

### 1. Markdown with Executable Blocks (e.g., MyST)
**Pros**: Git-friendly, easy to read
**Cons**: Less interactive than Jupyter, limited tooling
**Verdict**: Good for documentation, not for examples

### 2. Quarto Documents
**Pros**: Supports multiple languages, renders to many formats
**Cons**: Additional tool to learn, less ecosystem than Jupyter
**Verdict**: Consider for future documentation needs

### 3. Observable Notebooks
**Pros**: Excellent for web-based interactivity
**Cons**: JavaScript-focused, not Python-native
**Verdict**: Not suitable for Python library

### 4. Google Colab Links
**Pros**: Zero setup, runs in browser
**Cons**: Requires Google account, limited to Colab environment
**Verdict**: Can complement Jupyter, not replace

### 5. Streamlit Apps
**Pros**: Interactive web apps, great for demos
**Cons**: Not for learning/tutorials, different use case
**Verdict**: Consider for separate demo gallery

---

## Risks & Mitigations

### Risk 1: Maintenance Burden
**Risk**: Keeping notebooks in sync with Python files
**Mitigation**:
- Python files are source of truth
- Notebooks import from Python files
- Automated testing of notebooks

### Risk 2: Adoption Overhead
**Risk**: Users don't know Jupyter, additional setup
**Mitigation**:
- Provide setup guide
- Make Python files primary
- Jupyter is optional enhancement

### Risk 3: Version Control Complexity
**Risk**: Notebook JSON pollutes git history
**Mitigation**:
- Use nbstripout to clear outputs
- Provide .gitattributes configuration
- Regular git squash/cleanup

### Risk 4: CI/CD Slowdown
**Risk**: Testing notebooks takes longer
**Mitigation**:
- Cache notebook execution results
- Parallel testing
- Mark as optional/nightly tests

---

## Success Metrics

### Adoption Metrics
- Number of notebook opens (analytics)
- GitHub stars/forks
- User feedback (issues/discussions)

### Quality Metrics
- Notebook execution success rate
- User completion rate (analytics)
- Time to first successful run

### Engagement Metrics
- Workshop attendance (if using notebooks)
- Community-contributed notebooks
- StackOverflow questions referencing notebooks

---

## Conclusion

**Final Recommendation**: **Hybrid Approach with Phased Rollout**

1. **Keep** all existing Python examples as primary
2. **Add** 4 high-value Jupyter notebooks (Phase 1)
3. **Evaluate** adoption after 3 months
4. **Expand** based on user feedback

**Rationale**:
- Python files provide tested, versionable reference
- Jupyter notebooks provide interactive learning
- Hybrid approach serves both beginners and advanced users
- Low risk (additive, not replacement)

**Next Steps**:
1. Create proof-of-concept: `notebooks/quickstart/01_hello_di.ipynb`
2. Get user feedback
3. Decide on full rollout vs. keep minimal

---

## Appendix: Example Notebook Structure

### Example: `notebooks/quickstart/01_hello_di.ipynb`

```markdown
# Your First Dependency Injection with di-effect

**Time**: 20 minutes
**Level**: Beginner
**Prerequisites**: Python 3.11+

## Learning Objectives
By the end of this notebook, you will:
- ✅ Understand what Dependency Injection is
- ✅ Register services with an Injector
- ✅ Resolve dependencies automatically
- ✅ Use Inject[T] markers

---

## Setup
```

```python
# Cell 1: Imports
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject

print("✅ Imports successful!")
```

```markdown
## What is Dependency Injection?

Dependency Injection (DI) is a design pattern where objects receive their dependencies from an external source rather than creating them.

**Without DI**:
```python
class UserService:
    def __init__(self):
        self.db = Database()  # Hard-coded dependency!
```

**With DI**:
```python
class UserService:
    def __init__(self, db: Inject[Database]):
        self.db = db  # Dependency injected!
```

---

## Step 1: Define Your Services
```

```python
# Cell 2: Define Database
class Database:
    def query(self, sql: str) -> str:
        return f"[DB] Executed: {sql}"

# Test it
db = Database()
print(db.query("SELECT * FROM users"))
```

```python
# Cell 3: Define UserService (with dependency)
class UserService:
    def __init__(self, db: Inject[Database]):
        self.db = db

    def get_user(self, user_id: int) -> str:
        return self.db.query(f"SELECT * FROM users WHERE id={user_id}")

print("✅ UserService defined")
```

```markdown
## Step 2: Register Services
```

```python
# Cell 4: Create Injector and register
injector = Injector()
injector.register(Database)
injector.register(UserService)

print("✅ Services registered")
print(f"   Registry size: {len(injector._registry._bindings)}")
```

```markdown
## Step 3: Resolve and Use
```

```python
# Cell 5: Resolve UserService
service = injector.resolve(UserService)

print(f"✅ Resolved: {service}")
print(f"   Type: {type(service).__name__}")
print(f"   Has database: {hasattr(service, 'db')}")
```

```python
# Cell 6: Use the service
result = service.get_user(123)
print(result)
```

```markdown
## 🎉 Congratulations!

You just:
1. Defined two classes with dependencies
2. Registered them with an Injector
3. Let di-effect wire them together automatically

---

## 🧪 Try It Yourself

Modify the code above to:
- [ ] Add a `Logger` class
- [ ] Inject `Logger` into `UserService`
- [ ] Print log messages before queries

**Hint**:
```python
class Logger:
    def log(self, message: str):
        print(f"[LOG] {message}")
```
```

```markdown
## Next Steps

- 📓 [Result Basics](./02_result_basics.ipynb) - Error handling
- 📓 [First Pipeline](./03_first_pipeline.ipynb) - Build your first pipeline
- 📚 [Python Examples](../../examples/foundations/) - Complete reference
```

This notebook structure provides:
- Clear learning objectives
- Progressive disclosure (one concept per cell)
- Runnable examples after each explanation
- Exercises for practice
- Next steps for continued learning

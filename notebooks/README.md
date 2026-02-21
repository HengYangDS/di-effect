# Jupyter Notebooks - Interactive Learning

**Status**: 🚀 **Active** (3 notebooks covering foundations)

Interactive Jupyter notebooks for hands-on learning of di-effect patterns.

---

## Why Jupyter Notebooks?

**Complement, not replace** the Python examples:

| Python Examples (`examples/`) | Jupyter Notebooks (`notebooks/`) |
|-------------------------------|----------------------------------|
| ✅ Production-ready code      | 🎓 Interactive learning |
| ✅ Tested in CI/CD           | 🧪 Experimentation |
| ✅ Git-friendly              | 📊 Rich visualizations |
| ✅ Import in your code       | 📝 Progressive tutorials |
| **Use for**: Reference, testing | **Use for**: Learning, workshops |

---

## Getting Started

### 1. Install Jupyter (Optional)

```bash
# Install with notebook dependencies
pip install -e ".[notebooks]"

# Or manually
pip install jupyter ipykernel
```

### 2. Launch Jupyter

```bash
jupyter notebook --notebook-dir=notebooks
```

Your browser will open to `http://localhost:8888`

### 3. Open a Notebook

Start with: **`quickstart/01_hello_di.ipynb`**

---

## Available Notebooks

### Quickstart Series (⭐ START HERE)

Complete these 3 notebooks in order for a solid foundation:

#### 📓 01_hello_di.ipynb
**Time**: 20 minutes | **Level**: Beginner | **Status**: ✅ Complete

Your first dependency injection example. Learn to:
- Register services with an Injector
- Resolve dependencies automatically
- Use `Inject[T]` markers
- Apply fluent API patterns

**Interactive features**:
- ✅ Runnable code cells
- ✅ Inline exercises with solutions
- ✅ Real-time feedback

---

#### 📓 02_result_patterns.ipynb
**Time**: 25 minutes | **Level**: Beginner | **Status**: ✅ Complete

Error handling without exceptions using `Result[E, T]`. Learn to:
- Use Success/Failure instead of try/catch
- Transform values with map()
- Chain operations with flat_map()
- Build railway-oriented programming patterns

**Interactive features**:
- ✅ 6 progressive examples
- ✅ Validation pipeline exercise
- ✅ Real-world error handling patterns

---

#### 📓 03_first_pipeline.ipynb
**Time**: 30 minutes | **Level**: Intermediate | **Status**: ✅ Complete

Build your first data transformation pipeline. Learn to:
- Define steps with @step decorator
- Automatic dependency resolution
- Parallel execution of independent steps
- Optional parameters and DAG visualization

**Interactive features**:
- ✅ 5 realistic examples (ETL, stock analysis)
- ✅ Performance comparison of parallel execution
- ✅ Complex DAG with multiple dependencies
- ✅ Text processing exercise

---

### Coming Soon

#### 📓 04_effect_patterns.ipynb
**Time**: 25 minutes | **Level**: Intermediate
Combine Result with dependency injection using Effect[R, E, T].

#### 📓 Advanced: pipeline_dsl.ipynb
**Time**: 60 minutes | **Level**: Intermediate
Complete DSL coverage with interactive visualizations.

#### 🎯 Workshop: build_your_pipeline.ipynb
**Time**: 90 minutes | **Level**: Intermediate
Hands-on workshop with exercises and solutions.

---

## Notebook vs Python Files

### When to Use Notebooks

✅ **Learning di-effect for the first time**
- Interactive exploration
- Immediate feedback
- Step-by-step guidance

✅ **Teaching workshops or demos**
- Live coding
- Student exercises
- Inline visualizations

✅ **Experimenting with APIs**
- Try different parameters
- Compare results
- Prototype quickly

### When to Use Python Files

✅ **Production code**
- CI/CD integration
- Automated testing
- Version control

✅ **Quick reference**
- Run complete examples
- Copy-paste patterns
- Import in your projects

✅ **Integration testing**
- Pytest integration
- Coverage reporting
- Linting/type checking

**Recommendation**: Start with notebooks to learn, then use Python examples as reference.

---

## Feedback & Contribution

This is a **proof of concept**. We want your input!

### 💬 Tell Us:
- Are notebooks helpful for learning?
- Which topics need notebooks most?
- What's missing from the current notebook?

**Open an issue**: [di-effect Issues](https://github.com/your-org/di-effect/issues)

### 🤝 Contribute:
Want to create a notebook? We'd love to see:
- Domain-specific examples (quant, data eng, ML)
- Advanced pattern workshops
- Troubleshooting guides

See [CONTRIBUTING.md](../CONTRIBUTING.md) for guidelines.

---

## Technical Notes

### Clean Git History

**Problem**: Jupyter notebooks store outputs in JSON, polluting git diffs.

**Solution**: Use `nbstripout` to auto-strip outputs before commit:

```bash
pip install nbstripout
nbstripout --install
```

Now notebooks commit without outputs, keeping diffs clean.

### CI/CD Testing

Notebooks are tested automatically:

```bash
pytest tests/integration/test_notebooks.py
```

This ensures all cells execute without errors.

### Mermaid Diagrams

To render Mermaid diagrams in notebooks:

```python
from IPython.display import HTML

mermaid_code = export_mermaid(spec)
html = f'''
<div class="mermaid">{mermaid_code}</div>
<script src="https://cdn.jsdelivr.net/npm/mermaid/dist/mermaid.min.js"></script>
<script>mermaid.initialize({{startOnLoad:true}});</script>
'''
HTML(html)
```

---

## Alternative Platforms

### Google Colab

Run notebooks in the cloud (no setup):

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/your-org/di-effect/blob/main/notebooks/quickstart/01_hello_di.ipynb)

**Note**: You'll need to install di-effect in Colab:
```python
!pip install di-effect-core
```

### Binder

Launch interactive environment:

[![Binder](https://mybinder.org/badge_logo.svg)](https://mybinder.org/v2/gh/your-org/di-effect/main?filepath=notebooks)

---

## FAQ

**Q: Do I need Jupyter to use di-effect?**
A: No! All examples are available as Python files in `examples/`.

**Q: Can I use Jupyter notebooks in production?**
A: Generally no. Notebooks are for learning/exploration. Use Python files for production.

**Q: Will all Python examples be converted to notebooks?**
A: No. Notebooks complement Python examples, not replace them.

**Q: How do I report notebook bugs?**
A: Open an issue with the `notebook` label.

**Q: Can I use VS Code instead of Jupyter?**
A: Yes! VS Code has excellent notebook support.

---

## Resources

- [Jupyter Documentation](https://jupyter.org/documentation)
- [Jupyter Notebook Tutorial](https://jupyter-notebook.readthedocs.io/)
- [VS Code Jupyter Extension](https://code.visualstudio.com/docs/datascience/jupyter-notebooks)

---

**Total Learning Time**: ~75 minutes for quickstart series
**Status**: Active development - [Give Feedback](https://github.com/your-org/di-effect/issues/new?labels=notebook,feedback)

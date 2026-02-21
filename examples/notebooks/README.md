# Jupyter Notebooks - Interactive Learning

**Status**: 🚀 **Active** (3 notebooks covering foundations)

Interactive Jupyter notebooks for hands-on learning of di-effect patterns.

______________________________________________________________________

## Why Jupyter Notebooks?

**Complement, not replace** the Python examples:

| Python Examples (`examples/`)   | Jupyter Notebooks (`examples/notebooks/`) |
| ------------------------------- | ----------------------------------------- |
| ✅ Production-ready code        | 🎓 Interactive learning                   |
| ✅ Tested in CI/CD              | 🧪 Experimentation                        |
| ✅ Git-friendly                 | 📊 Rich visualizations                    |
| ✅ Import in your code          | 📝 Progressive tutorials                  |
| **Use for**: Reference, testing | **Use for**: Learning, workshops          |

______________________________________________________________________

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
jupyter notebook --notebook-dir=examples/notebooks
```

Your browser will open to `http://localhost:8888`

### 3. Open a Notebook

Start with: **`quickstart/01_hello_di.ipynb`**

______________________________________________________________________

## Available Notebooks

### Quickstart Series (⭐ START HERE)

Complete these 4 notebooks in order for a solid foundation:

#### 📓 hello_di.ipynb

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

#### 📓 result_patterns.ipynb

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

#### 📓 first_pipeline.ipynb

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

#### 📓 production_patterns.ipynb

**Time**: 45 minutes | **Level**: Advanced | **Status**: ✅ Complete

Production-ready patterns for robust pipelines. Learn to:

- Implement retry with exponential backoff
- Add structured JSON logging
- Use checkpoints for crash recovery
- Handle errors with Result[E, T]
- Monitor performance with timing

**Interactive features**:

- ✅ 5 production patterns with working code
- ✅ Retry simulation with flaky API
- ✅ Checkpoint save/resume demonstration
- ✅ Result-based error pipeline
- ✅ Performance monitoring decorator

### Coming Soon

#### 📓 05_effect_patterns.ipynb

**Time**: 25 minutes | **Level**: Intermediate
Combine Result with dependency injection using Effect[R, E, T].

#### 📓 Advanced: pipeline_dsl.ipynb

**Time**: 60 minutes | **Level**: Intermediate
Complete DSL coverage with interactive visualizations.

#### 🎯 Workshop: build_your_pipeline.ipynb

**Time**: 90 minutes | **Level**: Intermediate
Hands-on workshop with exercises and solutions.

______________________________________________________________________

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

______________________________________________________________________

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

______________________________________________________________________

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

______________________________________________________________________

## Alternative Platforms

### Google Colab

Run notebooks in the cloud (no setup):

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/your-org/di-effect/blob/main/examples/notebooks/quickstart/hello_di.ipynb)

**Note**: You'll need to install di-effect in Colab:

```python
!pip install di-effect-core
```

### Binder

Launch interactive environment:

[![Binder](https://mybinder.org/badge_logo.svg)](https://mybinder.org/v2/gh/your-org/di-effect/main?filepath=examples/notebooks)

______________________________________________________________________

## 🔧 Troubleshooting

### Common Issues and Solutions

#### Issue 1: ModuleNotFoundError

```
ModuleNotFoundError: No module named 'di_effect_core'
```

**Solution**: Install packages from repository root

```bash
pip install -e packages/di-effect-core
pip install -e packages/di-effect-data
```

#### Issue 2: Kernel Dies When Running Cells

**Symptoms**: Kernel crashes, notebook becomes unresponsive

**Solutions**:

1. **Restart kernel**: Kernel → Restart Kernel
1. **Clear outputs**: Cell → All Output → Clear
1. **Check memory**: Large datasets may exhaust RAM
1. **Update packages**: `pip install --upgrade jupyter ipykernel`

#### Issue 3: Cells Execute Out of Order

**Problem**: Running cells out of sequence causes errors

**Solution**: Always run cells top-to-bottom

- Use: Cell → Run All Above
- Or: Kernel → Restart & Run All

#### Issue 4: Mermaid Diagrams Don't Render

**Problem**: Mermaid code shows as text, not diagram

**Solutions**:

1. **Jupyter Classic**: Install extension

   ```bash
   pip install jupyter-mermaid
   jupyter nbextension enable --py jupyter_mermaid
   ```

1. **JupyterLab**: Install extension

   ```bash
   jupyter labextension install jupyterlab-mermaid
   ```

1. **VS Code**: Built-in support (should work automatically)

1. **Alternative**: Copy Mermaid code to https://mermaid.live for rendering

#### Issue 5: Import Errors in Notebook Cells

```python
ImportError: cannot import name 'Injector' from 'di_effect_core.injector'
```

**Solution**: Check import paths match installed packages

```python
# Correct import
from di_effect_core.injector.core import Injector

# Wrong import
from di_effect_core.injector import Injector  # Missing .core
```

### Getting Help

1. **Check error messages**: Read the full traceback
1. **Restart kernel**: Often fixes transient issues
1. **Run from fresh**: Kernel → Restart & Run All
1. **Check examples**: Compare with working Python examples in `examples/`
1. **Open issue**: If problem persists, report with notebook + error

______________________________________________________________________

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

**Q: Which Python version is required?**
A: Python 3.11+ recommended for notebooks. Core library supports 3.6-3.13.

**Q: Can I run notebooks in Google Colab?**
A: Yes, but you'll need to install packages first:

```python
!pip install git+https://github.com/your-org/di-effect.git#subdirectory=packages/di-effect-core
```

______________________________________________________________________

## Resources

- [Jupyter Documentation](https://jupyter.org/documentation)
- [Jupyter Notebook Tutorial](https://jupyter-notebook.readthedocs.io/)
- [VS Code Jupyter Extension](https://code.visualstudio.com/docs/datascience/jupyter-notebooks)

**Total Learning Time**: ~2 hours for complete quickstart series (4 notebooks)
**Status**: Active development - [Give Feedback](https://github.com/your-org/di-effect/issues/new?labels=notebook,feedback)

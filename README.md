# Notebook Doctor

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Unique50101/notebookdoctor/blob/main/examples/NotebookDoctor.ipynb) [![Open in VS Code](https://img.shields.io/badge/VS_Code-Open_notebook-007ACC)](https://vscode.dev/github/Unique50101/notebookdoctor/blob/main/examples/NotebookDoctor.ipynb) [![Jupyter notebook](https://img.shields.io/badge/Jupyter-View_notebook-F37626)](https://github.com/Unique50101/notebookdoctor/blob/main/examples/NotebookDoctor.ipynb)

Find out why a Python notebook that worked for its author fails on your machine. Notebook Doctor reads a saved notebook and points to the cells worth fixing first. The checker runs locally with Python 3.10+ and the standard library. It needs no account or AI key.

![Sample scan showing a score of 70 and three findings in cells 1, 3 and 4](https://raw.githubusercontent.com/Unique50101/notebookdoctor/main/docs/report.svg)

## Try it in one minute

Install the published package. To try the sample commands, run them from a checkout of this repository.

```sh
python -m pip install notebookdoctor==0.1.0
nbdoc check examples/broken.ipynb
nbdoc verify examples/healthy.ipynb
```

Use `python -m nbdoc` if the shell cannot find `nbdoc`. The longer `notebookdoctor` command works too. To install from source, run `python -m pip install .`.

## Read a report

| Check | What it tells you |
| --- | --- |
| Names and execution order | A top-level statement refers to an unknown name, or saved execution counts go backwards or repeat. Move the setup cell before its first use and rerun. |
| Dependencies | A top-level import has no matching local distribution or adjacent module. Check the project's requirements. Single-package exact pip pins are compared with local version metadata. |
| Files and Drive | Common literal file reads resolve relative to the notebook folder. Colab Drive paths need mounting or adapting. |
| Python and GPU | A cell fails to compile under the current Python, or a literal requests CUDA. GPU availability needs a runtime check. |
| IPython commands | Shell and magic commands need kernel review. Standalone shell pip installs can be normalized automatically. |

The health score starts at 100 and loses ten points per distinct finding per cell, down to zero. A clean score means the static checks found nothing. Dynamic imports, function bodies, conditional definitions, computed paths, environment differences and files created by earlier cells can cause missed findings or false alarms.

## Repair a copy

```sh
notebookdoctor repair model.ipynb
nbdoc check model.repaired.ipynb
```

Repair clears saved code outputs and execution counts and converts standalone single-line `!pip install` cells to `%pip install`. It writes a sibling file and refuses to overwrite an existing copy. Review the suggestions for missing data and cell ordering manually.

## Verify a trusted notebook

`nbdoc verify model.ipynb` executes plain Python cells in document order in one fresh virtual environment with no third-party packages. The notebook directory is the working directory. A failure traceback identifies the cell. The run has a 120-second timeout. Verification runs with your account's filesystem and network access. Only run it on code you trust. For IPython magics, local imports, third-party dependencies, GPU workloads or Colab services, use the intended notebook kernel and restart/run all.

## Python, Jupyter and Colab

Open the Colab badge for a self-contained demo, or upload your own notebook to the Files panel. In Jupyter use the paths on your own machine.

```python
%pip install notebookdoctor==0.1.0
```

```python
import nbdoc

report = nbdoc.diagnose("/content/model.ipynb")
report  # Displays a color-coded card in the cell output
```

## GitHub Action

The included workflow tests this repository and checks its healthy example. To try the composite action in another repository, add these steps to a job with Python 3.10+.

```yaml
steps:
  - uses: actions/checkout@v4
  - uses: Unique50101/notebookdoctor@v0.1.0
    with:
      notebook: notebooks/model.ipynb
```

The action performs a static check and fails on any finding. For local automation use `nbdoc check --json --strict model.ipynb`. Exit codes are 0 for success, 1 for strict-mode findings, and 2 for an input or execution error.

## VS Code

Install the wheel where the VS Code process can find the `nbdoc` command. Launch the included extension locally with `code --extensionDevelopmentPath="/absolute/path/to/notebookdoctor/vscode"`. Open a local Python notebook in a trusted workspace and run **Notebook Doctor: Check Saved Notebook** from the command palette. Results appear in the Notebook Doctor output panel.

## Development

Run `python -m unittest discover -s tests -v` from the project root. The two notebooks under `examples/` provide a passing execution case and a reproducible diagnostic case. The Apache 2.0 license is included in LICENSE.

Terminal reports use red for errors, amber for warnings and cyan for information. Every finding also has a text label. Redirected output stays plain. Set NO_COLOR to disable terminal color.

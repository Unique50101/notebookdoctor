"""Static notebook diagnosis and conservative copy repairs."""
import ast
import builtins
import json
import re
import symtable
import sys
from importlib import metadata
from pathlib import Path
from .report import Report


def _read(path):
    book = json.loads(Path(path).read_text(encoding="utf8"))
    if not isinstance(book, dict) or book.get("nbformat") != 4 or not isinstance(book.get("cells"), list):
        raise ValueError("Expected a version 4 Jupyter notebook")
    for cell in book["cells"]:
        if not isinstance(cell, dict) or not isinstance(cell.get("source"), (list, str)):
            raise ValueError("Invalid notebook cell")
        if not all(isinstance(line, str) for line in cell["source"]):
            raise ValueError("Invalid cell source")
    language = book.get("metadata", {}).get("kernelspec", {}).get("language", "python")
    if language.lower() != "python":
        raise ValueError("Choose a Python notebook")
    return book


def diagnose(path):
    """Return a JSON-compatible score and cell-specific findings without running cells."""
    path = Path(path)
    book = _read(path)
    known = set(dir(builtins)) | {"__name__", "display", "get_ipython"}
    packages = metadata.packages_distributions()
    findings = []
    previous = 0
    for cellno, cell in enumerate(book["cells"], 1):
        if cell.get("cell_type") != "code":
            continue
        def flag(rule, message):
            issue = dict(cell=cellno, rule=rule, message=message)
            if issue not in findings:
                findings.append(issue)

        source = "".join(cell["source"])
        for package, expected in re.findall(r"(?m)^[!%]pip +install +([A-Za-z0-9_.-]+)==([A-Za-z0-9_.+!-]+) *$", source):
            try:
                installed = metadata.version(package)
            except metadata.PackageNotFoundError:
                installed = None
            if installed != expected:
                flag("version", f"Notebook pins {package}=={expected}. Local version: {installed or 'missing'}.")
        count = cell.get("execution_count")
        if isinstance(count, int):
            if count <= previous:
                flag("order", "Saved execution counts are out of order. Restart and run all cells.")
            previous = count
        if source.lstrip().startswith("%%"):
            flag("magic", "Cell magic skipped. Check this cell in its intended kernel.")
            continue
        lines = source.splitlines()
        for i, line in enumerate(lines):
            if line.lstrip().startswith(("!", "%")):
                if line.startswith("!pip install "):
                    flag("pip", "Use %pip install to target the active notebook kernel.")
                else:
                    flag("magic", "Check this IPython command in the intended runtime.")
                lines[i] = line[:len(line)-len(line.lstrip())] + "pass"
        try:
            tree = ast.parse("\n".join(lines))
            compile(tree, "<cell>", "exec")
        except SyntaxError as error:
            flag("syntax", f"Python {sys.version_info.major}.{sys.version_info.minor} cannot parse line {error.lineno}: {error.msg}")
            continue
        for stmt in tree.body:
            table = symtable.symtable(ast.unparse(stmt), "<cell>", "exec")
            for symbol in table.get_symbols():
                name = symbol.get_name()
                if symbol.is_referenced() and name not in known and not symbol.is_assigned():
                    flag("name", f"{name} may be undefined here. Define or import it earlier.")
            for symbol in table.get_symbols():
                if symbol.is_assigned() or symbol.is_imported():
                    known.add(symbol.get_name())
            if isinstance(stmt, (ast.Import, ast.ImportFrom)):
                modules = [a.name for a in stmt.names] if isinstance(stmt, ast.Import) else [stmt.module or ""]
                for module in modules:
                    root = module.split(".")[0]
                    if root and root not in sys.stdlib_module_names and root not in packages and not any(
                        p.exists() for p in (path.parent / root, path.parent / (root + ".py"))
                    ):
                        flag("dependency", f"Cannot locate {root} in local package metadata. Check the project's requirements.")
            for node in ast.walk(stmt):
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    if node.value.startswith("/content/drive/"):
                        flag("drive", "Google Drive path detected. Mount Drive or supply a local path.")
                    if re.fullmatch(r"cuda(?::\d+)?", node.value):
                        flag("gpu", "CUDA device requested. Check GPU availability or add a CPU fallback.")
                if isinstance(node, ast.Call) and node.args and isinstance(node.args[0], ast.Constant):
                    name = ast.unparse(node.func)
                    filename = node.args[0].value
                    if (name == "open" or name.endswith((".read_csv", ".read_excel"))) and isinstance(filename, str):
                        mode = node.args[1] if len(node.args)>1 else next((k.value for k in node.keywords if k.arg=="mode"), ast.Constant("r"))
                        if name == "open" and (not isinstance(mode, ast.Constant) or not str(mode.value).startswith("r")):
                            continue
                        if "://" not in filename and not (path.parent / filename).exists():
                            flag("file", f"Missing {filename}. Supply it relative to the notebook or update the path.")
    return Report(score=max(0, 100 - 10 * len(findings)), findings=findings)


def repair(path):
    """Normalize standalone pip cells and clear stale outputs in a new copy."""
    path = Path(path)
    book = _read(path)
    for cell in book["cells"]:
        if cell.get("cell_type") == "code":
            source = "".join(cell["source"])
            if len(source.strip().splitlines()) == 1 and source.startswith("!pip install "):
                cell["source"] = "%" + source[1:]
            cell.update(outputs=[], execution_count=None)
    target = path.with_name(path.stem + ".repaired.ipynb")
    data = json.dumps(book, indent=1, ensure_ascii=False) + "\n"
    with target.open("x", encoding="utf8") as out:
        out.write(data)
    return target

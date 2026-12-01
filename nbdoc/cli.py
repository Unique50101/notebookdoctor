import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import venv

from . import _read, diagnose, repair


def verify(path):
    """Execute trusted plain Python cells in a fresh standard-library-only venv."""
    path = Path(path).resolve()
    book = _read(path)
    cells = [(i, "".join(c["source"])) for i, c in enumerate(book["cells"], 1) if c.get("cell_type")=="code"]
    with tempfile.TemporaryDirectory() as temp:
        venv.EnvBuilder(with_pip=False).create(temp)
        python = Path(temp) / ("Scripts/python.exe" if os.name=="nt" else "bin/python")
        runner = """import json,sys
scope = {'__name__': '__main__'}
for number, source in json.load(sys.stdin):
    exec(compile(source, f'<cell {number}>', 'exec'), scope)
"""
        subprocess.run([str(python), "-I", "-c", runner], input=json.dumps(cells),
                       text=True, cwd=path.parent, timeout=120, check=True)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="nbdoc")
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check")
    check.add_argument("path")
    check.add_argument("--json", action="store_true")
    check.add_argument("--strict", action="store_true")
    for cmd in ("repair", "verify"):
        commands.add_parser(cmd).add_argument("path")
    args = parser.parse_args(argv)
    try:
        if args.command == "repair":
            print(repair(args.path))
        elif args.command == "verify":
            verify(args.path)
            print("All code cells passed in a fresh Python environment.")
        else:
            result = diagnose(args.path)
            if args.json:
                print(json.dumps(result, indent=2))
            else:
                print(result.terminal())
            return int(args.strict and bool(result["findings"]))
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        print(error, file=sys.stderr)
        return 2
    return 0

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nbdoc.cli import main

raise SystemExit(main(["check", "--strict", "--", sys.argv[1]]))

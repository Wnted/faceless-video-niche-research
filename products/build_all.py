"""Build every product in one go (no Claude, no tokens). Prints a one-line summary per product, then checks everything.

python products/build_all.py [--check]    --check: fail if docs/listings.md is not what the build gives (used in CI)
"""
import runpy, sys
from pathlib import Path
here = Path(__file__).parent
sys.path.insert(0, str(here))
check = ["--check"] if "--check" in sys.argv else []
for name, argv in [("fact_book2", []), ("quiz_book", []), ("quiz_pack", []), ("picture_pack", []),
                   ("quiz_bundle", []), ("sudoku", []), ("word_search", []), ("designs", ["40"]),
                   ("preflight", []), ("listings", check)]:
    sys.argv = [name, *argv]
    runpy.run_path(str(here / f"{name}.py"), run_name="__main__")

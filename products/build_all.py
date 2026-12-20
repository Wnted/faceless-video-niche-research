"""Build every product in one go (no Claude, no tokens). Prints a one-line summary per product."""
import runpy, sys
from pathlib import Path
here = Path(__file__).parent
sys.path.insert(0, str(here))
for name, argv in [("fact_book", []), ("fact_book2", []), ("quiz_book", []), ("quiz_pack", []), ("picture_pack", []), ("sudoku", []), ("word_search", []), ("designs", ["40"]), ("listings", [])]:
    sys.argv = [name, *argv]
    runpy.run_path(str(here / f"{name}.py"), run_name="__main__")

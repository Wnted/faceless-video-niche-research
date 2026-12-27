"""Does our own sums again. A new script writes them in insight "calc", so that no reader (and no AI) has to trust them:
  "calc": [{"sum": "4/3 * pi * 2.75**3 * 7850 / 1000", "gives": 684, "unit": "tonnes"}, {"sum": "684 - 660", "gives": 24, "unit": "tonnes"}]
Every number in a sum must stand on a source page, be a result of an earlier sum, or be a plain conversion (CONST)."""
import ast, math, operator as O

import fact_numbers as N

OPS = {ast.Add: O.add, ast.Sub: O.sub, ast.Mult: O.mul, ast.Div: O.truediv, ast.Pow: O.pow}
NAMES = {"pi": math.pi}
# days, hours, minutes, unit changes and the numbers of simple shapes: nobody needs a source for these
CONST = {0, 1, 2, 3, 4, 5, 6, 7, 10, 12, 24, 30, 52, 60, 100, 365, 365.25, 1000, 3600, 86400, 1e6, 1e9, 1e12, .001, .01, .1, .5,
         2.54, 30.48, .3048, 3.281, 3.2808, 1.609, 1.60934, .6214, .621, 2.205, 2.2046, .4536, .45359, 28.35, 3.785, 1.8, 32, 273.15, 9.81, 5280, 8760, 8766}


def solve(text):
    """-> (value, the numbers used). Only + - * / ** and brackets; anything else raises ValueError."""
    used = []
    def go(n):
        if isinstance(n, ast.Expression): return go(n.body)
        if isinstance(n, ast.Constant) and type(n.value) in (int, float): used.append(float(n.value)); return float(n.value)
        if isinstance(n, ast.Name) and n.id in NAMES: return NAMES[n.id]
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub): return -go(n.operand)
        if isinstance(n, ast.BinOp) and type(n.op) in OPS:
            a, b = go(n.left), go(n.right)
            if isinstance(n.op, ast.Pow) and abs(b) > 20: raise ValueError("power is too big")
            r = OPS[type(n.op)](a, b)
            if isinstance(r, complex): raise ValueError("no real number")
            return r
        raise ValueError("only numbers, pi, + - * / ** and brackets")
    try: return go(ast.parse(str(text).replace(",", "").strip(), mode="eval")), used
    except (SyntaxError, ZeroDivisionError, OverflowError, RecursionError) as e: raise ValueError(str(e) or type(e).__name__)


def close(a, b, tol=.02): return abs(a - b) <= tol * max(abs(a), abs(b))


def check(calc, page_text=None):
    """-> (faults, the sums in words for the reader). page_text = all source pages of the script together; None = only do the sums again."""
    if not isinstance(calc, list) or not calc: return ['insight has no "calc" (see src/own_sum.py)'], ""
    bad, good, results = [], [], []
    page = [n.value for n in N.find(page_text or "")]
    for c in calc:
        if not isinstance(c, dict) or type(c.get("gives")) not in (int, float): bad.append(f"calc needs sum and gives: {c}"); continue
        try: v, used = solve(c.get("sum"))
        except ValueError as e: bad.append(f"cannot do the sum {c.get('sum')}: {e}"); continue
        if not close(v, c["gives"]): bad.append(f"{c['sum']} is {v:.6g}, not {c['gives']}")
        for u in used if page_text is not None else ():
            if u not in CONST and not any(close(u, x, .005) for x in results + page): bad.append(f"{u:g} in {c['sum']} stands on no source page")
        results += [v, float(c["gives"])]; good.append(f"{c['sum']} = {c['gives']} {c.get('unit', '')}".strip())
    return bad, "; ".join(good)

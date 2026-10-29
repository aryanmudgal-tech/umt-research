"""Arithmetic for the conversation model, done by Python rather than by the model.

The model never does arithmetic itself (see CLAUDE.md). Until this tool, that
rule made it refuse even a textbook check: asked for the reaction of a 200 N/m
spring at 0.01 m with TSI 0.25 (the chapter's Eq. 4.38), it would not multiply
the three numbers. Now it writes the expression and this module evaluates it.

Only arithmetic is accepted: numbers, + - * / ** (or ^), brackets, a few
functions and the constants pi and e. The expression is parsed, never run as
code, and exponents are capped so that no expression can tie up the machine.
"""

import ast
import math
import operator

FUNCTIONS = {
    "exp": math.exp, "ln": math.log, "log": math.log, "log10": math.log10, "log2": math.log2,
    "sqrt": math.sqrt, "sin": math.sin, "cos": math.cos, "tan": math.tan,
    "asin": math.asin, "acos": math.acos, "atan": math.atan,
    "sinh": math.sinh, "cosh": math.cosh, "tanh": math.tanh, "abs": abs,
}
CONSTANTS = {"pi": math.pi, "e": math.e}
_BINARY = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
           ast.Pow: operator.pow, ast.Mod: operator.mod}
_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}
MAX_EXPONENT = 1_000
MAX_LENGTH = 500


def _normalise(expression: str) -> str:
    """Accept the ways a person writes arithmetic: 2^3, 3·4, 3×4, −1, 6.1×10^-18, π."""
    text = expression.strip()
    for old, new in (("−", "-"), ("×", "*"), ("·", "*"), ("÷", "/"), ("π", "pi"), ("^", "**"), ("√", "sqrt")):
        text = text.replace(old, new)
    return text


def _value(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return float(node.value)
    if isinstance(node, ast.Name) and node.id in CONSTANTS:
        return CONSTANTS[node.id]
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY:
        return _UNARY[type(node.op)](_value(node.operand))
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY:
        left, right = _value(node.left), _value(node.right)
        if isinstance(node.op, ast.Pow) and (abs(right) > MAX_EXPONENT or abs(left) > 1e100):
            raise ValueError("exponent too large")
        return _BINARY[type(node.op)](left, right)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in FUNCTIONS and not node.keywords:
        return float(FUNCTIONS[node.func.id](*[_value(arg) for arg in node.args]))
    raise ValueError(f"not arithmetic: {ast.unparse(node)}")


def calculate(expression: str) -> dict:
    """{'expression', 'value', 'value_6_figures'} for an arithmetic expression, or {'error'}."""
    if len(expression) > MAX_LENGTH:
        return {"error": f"expression longer than {MAX_LENGTH} characters"}
    text = _normalise(expression)
    try:
        value = _value(ast.parse(text, mode="eval").body)
    except ZeroDivisionError:
        return {"error": "division by zero", "expression": text}
    except (SyntaxError, ValueError, TypeError, OverflowError) as exc:
        return {"error": f"cannot evaluate: {exc}", "expression": text}
    if math.isnan(value) or math.isinf(value):
        return {"error": "the result is not a finite number", "expression": text}
    return {"expression": text, "value": value, "value_6_figures": f"{value:.6g}"}

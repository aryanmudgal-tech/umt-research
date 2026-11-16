"""One finite element problem of unified mechanics theory, from description to checked report.

solve() takes a description, as a dict or JSON text, and returns a report written
here in Python, so that no model retypes a number, with every check it passed or
failed, and the stress and TSI at every Gauss point for scripts/plot_umt.py to draw.
A description that cannot be solved comes back as {"error": sentence}.

    {
      "title":    "DP600 bar, frozen TSI",
      "shape":    {"type": "round bar", "length": 0.025, "diameter": 0.0064},
                  {"type": "rectangular bar", "length": L, "height": h, "width": b},
                  {"type": "bar", "length": L, "area": A},
                  {"type": "pipe", "length": L, "outer_diameter": D, "thickness": t},
      "model":    "2d" or "3d" or "1d" (optional: 2d for the round, rectangular and pipe shapes, 1d for a bar),
      "mesh":     {"along": 48, "across": 16, "order": 2} (optional); for a pipe in 3d, "across" is
                  the elements around it and "wall" those through its wall,
      "material": {"E": 210e9, "nu": 0.3, "density": 7894} or {"name": "DP600"}; fatigue also
                  needs hardening_modulus, specific_heat, thermal_time, micro_yield,
                  defect_fraction and molar_mass (macro_yield is optional),
      "supports": "simply supported" or "cantilever" or "axial" (a specimen pulled along its axis, free to
                  contract) or [{"on": "left end", "fix": ["x", "y"]}],
      "loads":    [{"type": "uniform", "per_length": 98800, "direction": "-y", "from": 0, "to": L},
                   {"type": "point", "force": F, "direction": "-y", "at": x, "over": length},
                   {"type": "end moment", "moment": M}, {"type": "axial", "force": N},
                   {"type": "traction", "on": "top", "traction": [tx, ty]},
                   {"type": "body", "force_per_volume": [bx, by]}],
      "phi_k":    0.2 or "1 - exp(-ds*ms/R)" (optional, default 0),
      "phi_c":    the same (optional, default 0),
      "parameters": {"ds": "ds0*sin(pi*x/L)", "ds0": 100, "ms": 0.05585, "R": 8.3145, "L": 0.025},
      "dissipation": {"h0": 1e4} or {"H0": [[...]]} (optional, default none: sigma_v0 = 0),
      "analysis": {"type": "static"}, {"type": "vibration", "modes": 3},
                  {"type": "transient", "duration": T, "steps": n, "load_in_time": "sin(2*pi*30*t)"},
                  {"type": "fatigue", "frequency": 30, "reading": "A" or "B" or "both",
                   "seed": Phi_0, "critical": 0.995, "max_cycles": 1e9},
                  {"type": "sn_curve", "frequency": 30, "amplitudes": [330e6, ...] (optional), and the
                   options of fatigue}: the specimen pulled along its axis at each stress amplitude in turn,
                   for stress amplitude against cycles to crack initiation (leave the loads out),
                  {"type": "vacancy_entropy", "mechanism": "configurational" or "vibrational" or "both",
                   "from": 298, "to": 398}: the entropy of the vacancies in a steel against temperature,
                   Lee & Basaran (2022) Figs. 2 and 3 (no shape, supports or loads; material DP600),
      "sources":  {"E": "Lee & Basaran (2022), Table 2, p. 5"} (optional)
    }

Everything is in SI units: m, N, Pa, kg, s, K. x runs along the body from 0 to its
length, y is up and z sideways, both from the centre line. A formula may use x, y,
z, t, pi, the parameters and the functions in FUNCTIONS; it is parsed, never run as
code. A round bar in two dimensions is a strip whose width at each depth is the
chord of the circle; a distributed load acts through the section, as a force per
unit volume, so that no local bearing stress sits on the fibre that cracks first.

The loads of a fatigue analysis are the amplitudes of a fully reversed cycle.
"""

import ast
import json
import math
import time
import operator
from dataclasses import dataclass, fields

import numpy as np
from scipy.spatial import cKDTree

from tools.umt import fatigue_tests, vacancy_entropy, entropy, fatigue, fem, mesh

FUNCTIONS = {
    "exp": np.exp, "ln": np.log, "log": np.log, "log10": np.log10, "sqrt": np.sqrt, "abs": np.abs,
    "sin": np.sin, "cos": np.cos, "tan": np.tan, "asin": np.arcsin, "acos": np.arccos, "atan": np.arctan,
    "sinh": np.sinh, "cosh": np.cosh, "tanh": np.tanh, "min": np.minimum, "max": np.maximum,
}
_BINARY = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
           ast.Pow: operator.pow}
_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_AXES = {"x": 0, "y": 1, "z": 2}
MATERIALS = {"DP600": entropy.DP600}
_MACRO_YIELD = {"DP600": fatigue.MACRO_YIELD_DP600}
# where the values of a named material are printed, by the name a description gives them
_HELD_IN = {"DP600": ("Lee & Basaran (2022), Table 2",
                      {"molar_mass": "Lee & Basaran (2022), Table 1", "defect_fraction": "Lee & Basaran (2022), Section 3.6.1"})}
_LONG_NAMES = {"E": "elastic_modulus", "nu": "poisson_ratio"}

# What the server's 8 GB holds: a 3d mesh of 125,000 unknowns peaked below 2 GB on 2026-11-11. Time,
# not memory, is what grows: factoring it took 51 s, against 7 s at 56,000 and 1 s at 10,000.
MAX_UNKNOWNS = 130_000
MAX_STEPS = 20_000
MAX_CHANGING_STEPS = 2_000  # steps that must factor the stiffness again each time
FATIGUE_SECONDS = 150.0  # for one reading; the chat cannot wait much longer
SN_SECONDS = 240.0  # for a whole S-N curve, every amplitude and reading together
# Stress amplitudes of an S-N curve unless the description gives its own: the span of Lee & Basaran's Fig. 16,
# closer together near the micro yield stress where the life grows fastest, and one below it
SN_AMPLITUDES = (330e6, 320e6, 310e6, 300e6, 290e6, 280e6, 275e6, 270e6, 266e6, 264e6, 262e6, 255e6)
MESH_DISPLACEMENT = 0.01  # how much a finer mesh may move the result
MESH_STRESS = 0.02  # a peak stress wanders by about 1 % as the Gauss points shift against the surface
MESH_FATIGUE_STRESS = 0.01  # tighter, because a fatigue life answers strongly to the stress
BALANCE = 1e-8  # of the largest force or energy in it
SPAN_STATIONS = 11  # the report's table along the span: x = 0, L/10, ..., L


class ProblemError(ValueError):
    """A description that cannot be solved; the message says why, in a sentence."""


def evaluate(text, names, parameters=None, _open=()):
    """The value of a number or a formula: parsed, never run. Values may be numpy arrays."""
    if isinstance(text, (int, float)) and not isinstance(text, bool):
        return float(text)

    def value(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return float(node.value)
        if isinstance(node, ast.Name):
            if node.id in names:
                return names[node.id]
            if node.id == "pi":
                return math.pi
            if parameters and node.id in parameters:
                if node.id in _open:
                    raise ProblemError(f"{node.id} is defined in terms of itself")
                return evaluate(parameters[node.id], names, parameters, _open + (node.id,))
            raise ProblemError(f"the formula {text!r} uses {node.id}, whose value is not given")
        if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY:
            return _UNARY[type(node.op)](value(node.operand))
        if isinstance(node, ast.BinOp) and type(node.op) in _BINARY:
            return _BINARY[type(node.op)](value(node.left), value(node.right))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in FUNCTIONS and not node.keywords:
            return FUNCTIONS[node.func.id](*[value(argument) for argument in node.args])
        raise ProblemError(f"the formula {text!r} can use only arithmetic and {', '.join(sorted(FUNCTIONS))}")

    try:
        tree = ast.parse(str(text).strip(), mode="eval")
    except SyntaxError as exc:
        raise ProblemError(f"the formula {text!r} cannot be read") from exc
    return value(tree.body)


def _even(number):
    return 2 * max(1, math.ceil(number / 2))


def along_the_span(points, values, length, stations=SPAN_STATIONS):
    """[(x, the largest value at the Gauss points within half a station spacing of x)] at evenly spaced stations.

    The stretches cover the whole body, so the largest of these is the largest anywhere.
    """
    half = 0.5 * length / (stations - 1)
    found = []
    for x in np.linspace(0.0, length, stations):
        distance = np.abs(points[:, 0] - x)
        # a point on the edge of two stretches belongs to both, whichever way its rounding fell
        reach = max(half, distance.min()) + 1e-9 * length
        found.append((float(x), float(values[distance <= reach].max())))
    return found


def _number(mapping, key, where):
    if key not in mapping:
        raise ProblemError(f"{where} needs its {key}")
    try:
        return float(mapping[key])
    except (TypeError, ValueError) as exc:
        raise ProblemError(f"the {key} of {where} must be a number, got {mapping[key]!r}") from exc


@dataclass(frozen=True)
class Shape:
    kind: str  # "round bar", "rectangular bar", "bar" or "pipe"
    length: float
    height: float  # across y; the diameter of a round bar, the outer diameter of a pipe
    width: float
    area: float
    thickness: float = 0.0  # of a pipe's wall

    @staticmethod
    def read(described):
        if not isinstance(described, dict):
            raise ProblemError('the shape must say its type and size, for example {"type": "round bar", ...}')
        kind = described.get("type")
        where = f"a {kind}"
        if kind == "round bar":
            length, diameter = _number(described, "length", where), _number(described, "diameter", where)
            return Shape(kind, length, diameter, diameter, math.pi * diameter**2 / 4)
        if kind == "rectangular bar":
            length, height = _number(described, "length", where), _number(described, "height", where)
            width = _number(described, "width", where)
            return Shape(kind, length, height, width, height * width)
        if kind == "bar":
            length, area = _number(described, "length", where), _number(described, "area", where)
            return Shape(kind, length, math.sqrt(area), math.sqrt(area), area)
        if kind == "pipe":
            length, diameter = _number(described, "length", where), _number(described, "outer_diameter", where)
            thickness = _number(described, "thickness", where)
            if not 0 < thickness < diameter / 2:
                raise ProblemError("a pipe's wall must be thicker than nothing and thinner than its radius")
            area = math.pi * (diameter * thickness - thickness**2)
            return Shape(kind, length, diameter, diameter, area, thickness)
        raise ProblemError(f"unknown shape {kind!r}: use round bar, rectangular bar, pipe or bar")

    def default_model(self):
        return "1d" if self.kind == "bar" else "2d"

    def chord(self, X):
        """The width of a round section at each height y; of a pipe, its wall's width there."""
        radius = 0.5 * self.height
        width = 2 * np.sqrt(np.maximum(radius**2 - X[:, 1] ** 2, 0.0))
        if self.kind == "pipe":
            bore = radius - self.thickness
            width -= 2 * np.sqrt(np.maximum(bore**2 - X[:, 1] ** 2, 0.0))
        return width


@dataclass(frozen=True)
class Division:
    model: str
    along: int
    across: int  # for a pipe in 3d, the elements around it, a multiple of four
    order: int
    wall: int = 0  # for a pipe in 3d, the elements through its wall

    @staticmethod
    def read(shape, model, described):
        if model not in ("1d", "2d", "3d"):
            raise ProblemError(f"unknown model {model!r}: use 1d, 2d or 3d")
        if shape.kind == "bar" and model != "1d":
            raise ProblemError("a bar given by its area can only be modelled in 1d")
        described = described or {}
        slender = shape.length / shape.height
        along = {"1d": 40, "2d": _even(min(200, max(24, 4 * slender))), "3d": _even(min(40, max(12, 3 * slender)))}[model]
        # In 3d the time to factor grows fastest with the elements across, 12 across a 7 m beam took two
        # minutes, so a rectangle has 8 there; a round bar keeps 12, which its mesh of rings needs.
        across = {"1d": 1, "2d": 16, "3d": 12 if shape.kind == "round bar" else 8}[model]
        wall = 0
        if shape.kind == "pipe" and model == "3d":
            # 16 around; through the wall, layers about as thick as an element is wide around the outside, and at
            # least two: two across a wall half the radius thick moved the stress by 2.9% on a finer mesh
            across = 16
            wall = max(2, math.ceil(shape.thickness / (math.pi * shape.height / across)))
        return Division(model, int(described.get("along", along)), int(described.get("across", across)),
                        int(described.get("order", 2)), int(described.get("wall", wall)))

    def finer(self):
        # 2 more across in 3d: 6 more took a round bar's check from 15 s to 41 s, and a beam's past any wait
        across = self.across if self.model == "1d" else self.across + (8 if self.model == "2d" else 2)
        if self.wall:  # a pipe: 8 more around, keeping a multiple of four, and one more through the wall
            return Division(self.model, _even(1.5 * self.along), self.across + 8, self.order, self.wall + 1)
        return Division(self.model, _even(1.5 * self.along), _even(across), self.order)

    def unknowns(self):
        """About how many nodal displacements this division gives, before building it."""
        a, b, quadratic = self.along, self.across, self.order == 2
        if self.wall:  # a pipe: rings of nodes around the wall, at every station along it
            rings, around = self.wall + 1, b
            if not quadratic:
                return 3 * rings * around * (a + 1)
            corners = rings * around * (a + 1)
            midsides = (self.wall * around + rings * around) * (a + 1) + rings * around * a
            return 3 * (corners + midsides)
        if self.model == "1d":
            return (2 * a + 1) if quadratic else (a + 1)
        if self.model == "2d":
            return 2 * ((3 * a * b + 2 * (a + b) + 1) if quadratic else (a + 1) * (b + 1))
        section = b * b
        return 3 * ((4 * a * section + 3 * section + 2 * b * (a + 1)) if quadratic else (a + 1) * (b + 1) ** 2)

    def build(self, shape):
        if self.unknowns() > MAX_UNKNOWNS:
            raise ProblemError(
                f"a mesh of {self.along} by {self.across} has about {self.unknowns():,} unknowns, "
                f"more than the {MAX_UNKNOWNS:,} this machine can solve: use a coarser mesh or a 2d model"
            )
        if self.along < 1 or self.across < 1:
            raise ProblemError("the mesh needs at least one element each way")
        if self.model == "1d":
            return mesh.bar(shape.length, self.along, self.order)
        if self.model == "2d":
            return mesh.rectangle(shape.length, shape.height, _even(self.along), _even(self.across), self.order)
        if shape.kind == "pipe":
            try:
                return mesh.pipe(shape.length, shape.height, shape.thickness, _even(self.along), self.wall,
                                 self.across, self.order)
            except ValueError as exc:
                raise ProblemError(str(exc)) from None
        if shape.kind == "round bar":
            core, rings = _even(self.across / 3), max(2, self.across // 4)
            return mesh.round_bar(shape.length, shape.height, _even(self.along), core, rings, self.order)
        return mesh.box(shape.length, shape.height, shape.width, _even(self.along), _even(self.across),
                        _even(self.across), self.order)

    def describe(self):
        words = {"1d": "one-dimensional bar", "2d": "two-dimensional continuum (plane stress)",
                 "3d": "three-dimensional continuum"}[self.model]
        if self.wall:
            return (f"{words}, {self.along} elements along, {self.across} around, {self.wall} through the wall, "
                    f"order {self.order}")
        return f"{words}, {self.along} elements along, {self.across} across, order {self.order}"


def _material(described):
    if not isinstance(described, dict):
        raise ProblemError('the material must give its values, for example {"E": 210e9, "nu": 0.3, "density": 7894}')
    values, macro_yield = {}, None
    name = described.get("name")
    if name is not None:
        if name not in MATERIALS:
            raise ProblemError(f"no values are held for {name!r}: give them one by one (known: {', '.join(MATERIALS)})")
        chosen = MATERIALS[name]
        values = {field.name: getattr(chosen, field.name) for field in fields(chosen)}
        macro_yield = _MACRO_YIELD.get(name)
    for key, value in described.items():
        if key not in ("name", "plane", "macro_yield"):
            values[_LONG_NAMES.get(key, key)] = float(value)
    if described.get("macro_yield") is not None:
        macro_yield = float(described["macro_yield"])
    for needed, word in (("elastic_modulus", "E"), ("density", "density")):
        if needed not in values:
            raise ProblemError(f"the material needs its {word}")
    return values, macro_yield, described.get("plane", "stress")


def _direction(text):
    text = str(text).strip().lower()
    sign = -1.0 if text.startswith("-") else 1.0
    axis = _AXES.get(text.lstrip("+-"))
    if axis is None:
        raise ProblemError(f'unknown direction {text!r}: use "x", "-y" and so on')
    return axis, sign


class Model:
    """One description at one mesh division: the body, its supports and its load vector."""

    def __init__(self, described, division):
        self.described, self.division = described, division
        self.shape = Shape.read(described.get("shape"))
        self.values, self.macro_yield, plane = _material(described.get("material"))
        self.parameters = described.get("parameters") or {}
        grid = division.build(self.shape)
        self.dim = grid.dim
        if self.dim > 1 and "poisson_ratio" not in self.values:
            raise ProblemError("the material needs its nu for a 2d or 3d model")
        elastic = fem.Elastic(self.values["elastic_modulus"], self.values.get("poisson_ratio", 0.0),
                              self.values["density"], plane)
        section = {"1d": self.shape.area, "3d": 1.0}.get(
            division.model, self.shape.chord if self.shape.kind in ("round bar", "pipe") else self.shape.width
        )
        self.body = fem.Body(grid, elastic, section)
        self.supports = self._supports(described.get("supports"))
        self.time_function = None
        # what a solution leaves for pictures: values at every Gauss point ("maps"), the largest TSI
        # against cycles ("histories"), and the columns of the report's table along the span
        self.fields = {"maps": {}, "histories": {}, "along": []}

    def _supports(self, described):
        body, sets = self.body, self.body.mesh.sets
        if described == "simply supported":
            return fem.simply_supported(body)
        if described == "axial":
            return fem.held_along(body)
        if described == "cantilever":
            supports = fem.Supports(body)
            for direction in range(self.dim):
                supports.fix(sets["left end"], direction)
            return supports
        if isinstance(described, str):
            raise ProblemError(f"unknown supports {described!r}: use simply supported, cantilever, axial or a list")
        if not described:
            raise ProblemError("the description needs its supports")
        supports = fem.Supports(body)
        for item in described:
            where = item.get("on")
            if where not in sets:
                raise ProblemError(f"there is no {where!r} to support: this body has {', '.join(sets)}")
            for axis in item.get("fix", []):
                direction = _AXES.get(str(axis).lower())
                if direction is None or direction >= self.dim:
                    raise ProblemError(f"cannot hold direction {axis!r} in a {self.division.model} model")
                supports.fix(sets[where], direction, float(item.get("value", 0.0)))
        return supports

    def phi(self, formula):
        """A TSI as Body.tsi takes it: a number stays a number, a formula becomes a function of (X, t)."""
        if isinstance(formula, (int, float)) and not isinstance(formula, bool):
            return float(formula)
        if formula is None:
            return 0.0

        def field(X, t=0.0):
            zero = np.zeros(len(X))
            names = {"x": X[:, 0], "y": X[:, 1] if self.dim > 1 else zero, "z": X[:, 2] if self.dim > 2 else zero, "t": t}
            return evaluate(formula, names, self.parameters) + zero

        return field

    def changes_in_time(self, formula):
        if not isinstance(formula, str):
            return False
        return any(isinstance(n, ast.Name) and n.id == "t" for n in ast.walk(ast.parse(formula, mode="eval")))

    def _on_stretch(self, start, end, total, axis, sign):
        """A total force shared over the section between two stations, as a force per unit volume."""
        body = self.body
        on = (body.points[:, 0] >= start) & (body.points[:, 0] <= end)
        if not on.any():
            raise ProblemError(f"no part of the body lies between x = {start} and x = {end}")
        density = np.zeros((len(on), self.dim))
        density[on, axis] = sign * total / body.volume[on].sum()
        return body.body_force(density)

    def force(self):
        """f_ext, Eq. (13), from the loads described."""
        loads = self.described.get("loads")
        if not loads:
            raise ProblemError("the description needs at least one load")
        body, shape = self.body, self.shape
        total = np.zeros(body.ndof)
        for load in loads:
            kind = load.get("type") if isinstance(load, dict) else load
            if kind == "uniform":
                axis, sign = _direction(load.get("direction", "-y"))
                start, end = float(load.get("from", 0.0)), float(load.get("to", shape.length))
                amount = _number(load, "per_length", "a uniform load") * (end - start)
                total += self._on_stretch(start, end, amount, axis, sign)
            elif kind == "point":
                axis, sign = _direction(load.get("direction", "-y"))
                at = _number(load, "at", "a point load")
                reach = float(load.get("over", shape.length / 12))
                if reach < 2 * shape.length / self.division.along:
                    raise ProblemError(f"a point load over {reach} m is shorter than two elements of this mesh: "
                                       "use more elements along the body")
                total += self._on_stretch(at - reach / 2, at + reach / 2, _number(load, "force", "a point load"), axis, sign)
            elif kind == "end moment":
                if self.dim == 1:
                    raise ProblemError("a one-dimensional bar has no bending: use a 2d or 3d model")
                moment = _number(load, "moment", "an end moment")
                inertia = float((body.points[:, 1] ** 2 * body.volume).sum()) / shape.length

                def pull(sign):
                    def traction(X):
                        out = np.zeros((len(X), self.dim))
                        out[:, 0] = sign * moment * X[:, 1] / inertia
                        return out
                    return traction

                total += body.traction(body.mesh.sets["left end"], pull(1.0))
                total += body.traction(body.mesh.sets["right end"], pull(-1.0))
            elif kind == "axial":
                t = np.zeros(self.dim)
                t[0] = _number(load, "force", "an axial load") / self._end_area()
                total += body.traction(body.mesh.sets["right end"], t)
            elif kind == "traction":
                where = load.get("on")
                if where not in body.mesh.sets:
                    raise ProblemError(f"there is no {where!r} to load: this body has {', '.join(body.mesh.sets)}")
                t = np.zeros(self.dim)
                given = load.get("traction", [])
                t[: len(given)] = given
                part = body.traction(body.mesh.sets[where], t)
                if not np.abs(part).max() > 0:
                    raise ProblemError(f"the {where} of this model has no width to take a traction: use a uniform load")
                total += part
            elif kind == "body":
                total += body.body_force(np.resize(np.asarray(load.get("force_per_volume"), dtype=float), self.dim))
            else:
                raise ProblemError(f"unknown load {kind!r}: use uniform, point, end moment, axial, traction or body")
        return total

    def axial_force(self, total):
        """f_ext of a pull along the axis, total in N, spread evenly over the right end."""
        t = np.zeros(self.dim)
        t[0] = total / self._end_area()
        return self.body.traction(self.body.mesh.sets["right end"], t)

    def _end_area(self):
        return float(self.body.traction(self.body.mesh.sets["right end"], np.eye(self.dim)[0]).sum())

    def rate_response(self):
        """H0 of Eq. (15) from the description, or None for sigma_v0 = 0."""
        described = self.described.get("dissipation")
        if not described:
            return None
        if "H0" in described:
            H = np.asarray(described["H0"], dtype=float)
        elif "h0" in described:
            shear = {1: [], 2: [0.5], 3: [0.5, 0.5, 0.5]}[self.dim]  # a shear strain rate is twice its tensor part
            H = float(described["h0"]) * np.diag([1.0] * self.dim + shear)
        else:
            raise ProblemError('dissipation needs "h0" or "H0"')
        if H.shape != (self.body.ncomp, self.body.ncomp):
            raise ProblemError(f"H0 must be {self.body.ncomp} by {self.body.ncomp} for this model")
        if np.linalg.eigvalsh(0.5 * (H + H.T)).min() < 0:
            raise ProblemError("this H0 would supply energy: Eq. (4) needs a positive response")
        return H

    def entropy_material(self):
        wanted = [f.name for f in fields(entropy.FatigueMaterial)]
        missing = [name for name in wanted if name not in self.values]
        if missing:
            raise ProblemError(f"fatigue needs these values of the material as well: {', '.join(missing)}")
        return entropy.FatigueMaterial(**{name: self.values[name] for name in wanted})

    def away_from_supports(self):
        """Which Gauss points lie more than half the depth from every support."""
        nodes = self.body.mesh.nodes[np.unique(self.supports.dofs // self.dim)]
        distance, _ = cKDTree(nodes).query(self.body.points)
        return distance > 0.5 * self.shape.height

    def station(self, x):
        """The node on the centre line nearest a station along the body."""
        nodes = self.body.mesh.nodes
        off = np.abs(nodes[:, 1:]).sum(axis=1) if self.dim > 1 else np.zeros(len(nodes))
        return int(np.argmin(np.abs(nodes[:, 0] - x) + off * 1e3))


def _result(results, name, value, shown):
    results.append({"name": name, "value": value, "shown": shown})


def _mm(value):
    return f"{value * 1e3:.4g} mm"


def _mpa(value):
    return f"{value / 1e6:.4g} MPa"


def _newtons(value):
    return f"{value / 1e3:.4g} kN" if abs(value) >= 1e3 else f"{value:.4g} N"


def _tsi(value):
    return f"{value:.3g}"


def _status(ok):
    return "pass" if ok else "fail"


def _rigid_checks(model, checks, H=None, phi_c=0.0, phi_k=0.0):
    """What Section 8 of the formulation calls an especially useful implementation check, and the mass."""
    body = model.body
    K = body.stiffness(phi_k)
    worst = max(float(np.abs(K @ body.translation(a)).max()) for a in range(body.dim)) / float(abs(K).max())
    ok = worst < BALANCE
    if H is not None:
        C = body.damping(H, phi_c)
        scale = float(abs(C).max()) or 1.0
        ok = ok and max(float(np.abs(C @ body.translation(a)).max()) for a in range(body.dim)) / scale < BALANCE
    checks.append({"name": "internal forces resist no rigid translation", "status": _status(ok),
                   "detail": "Kk r = 0" + (" and Cc r = 0" if H is not None else "") + " (formulation, Section 8)"})
    r = body.translation(0)
    mass = r @ body.mass() @ r
    expected = body.material.density * body.volume.sum()
    checks.append({"name": "the mass matrix is the physical mass", "status": _status(abs(mass / expected - 1) < BALANCE),
                   "detail": f"{mass:.5g} kg, with no TSI in it (Eq. 9)"})


def _equilibrium_check(model, force, solved, checks):
    body = model.body
    free = model.supports.free
    # measured against the internal forces being added up: a small load on a stiff body cancels
    # forces far larger than itself, so the load alone would hold it to better than rounding allows
    scale = float((abs(body.stiffness(solved.phi_k)) @ np.abs(solved.d)).max()) + float(np.abs(force).max())
    imbalance = float(np.abs(solved.reactions[free]).max()) / scale
    overall = max(abs(float(body.translation(a) @ (solved.reactions + force))) for a in range(body.dim)) / scale
    checks.append({"name": "equilibrium", "status": _status(max(imbalance, overall) < BALANCE),
                   "detail": "the reactions balance the applied load, and every free node is in balance"})


def _peaks(model, d, phi_k):
    body = model.body
    pristine = body.equivalent_stress(body.pristine_stress(d))
    carried = body.equivalent_stress(body.carried_stress(d, phi_k))
    return pristine, carried


def _reaction_results(model, solved, results):
    sets = model.body.mesh.sets
    axis = 1 if model.dim > 1 else 0
    for name, end in (("left reaction", "left end"), ("right reaction", "right end")):
        value = float(solved.reactions[sets[end] * model.dim + axis].sum())
        if name == "right reaction" and model.dim == 1 and not value:
            continue
        _result(results, name, value, _newtons(value))


def _displacement_results(model, d, results):
    u = d.reshape(-1, model.dim)
    _result(results, "largest displacement", float(np.linalg.norm(u, axis=1).max()),
            _mm(float(np.linalg.norm(u, axis=1).max())))
    if model.dim > 1:
        middle = model.station(model.shape.length / 2)
        value = abs(float(u[middle, 1]))
        _result(results, "midspan displacement", value, _mm(value))


def _static(model, checks, results, notes):
    described = model.described
    phi_k = model.phi(described.get("phi_k"))
    force = model.force()
    solved = fem.static(model.body, force, model.supports, phi_k)
    _displacement_results(model, solved.d, results)
    pristine, carried = _peaks(model, solved.d, phi_k)
    _result(results, "largest pristine stress", float(pristine.max()), _mpa(float(pristine.max())))
    _result(results, "largest carried stress", float(carried.max()), _mpa(float(carried.max())))
    _result(results, "largest structural TSI", float(solved.phi_k.max()), f"{solved.phi_k.max():.4g}")
    _reaction_results(model, solved, results)
    model.fields["maps"].update({"carried stress (equivalent)": carried,
                                 "axial stress σxx": model.body.carried_stress(solved.d, phi_k)[:, 0]})
    model.fields["along"] = [("Largest carried stress", carried, _mpa)]
    if described.get("phi_k") not in (None, 0, 0.0):  # without a TSI the pristine stress is the carried one
        model.fields["maps"].update({"pristine stress (equivalent)": pristine, "TSI": solved.phi_k})
        model.fields["along"].append(("Largest TSI", solved.phi_k, _tsi))
    _rigid_checks(model, checks, phi_k=phi_k)
    _equilibrium_check(model, force, solved, checks)
    if model.macro_yield and carried.max() > model.macro_yield:
        notes.append(f"The carried stress passes the macroscopic yield stress of {_mpa(model.macro_yield)}, "
                     "beyond the small-strain elastic scope of the formulation.")
    away = model.away_from_supports()
    if model.dim > 1 and away.any() and pristine.max() > 1.05 * pristine[away].max():
        _result(results, "largest pristine stress away from the supports", float(pristine[away].max()),
                _mpa(float(pristine[away].max())))
        notes.append("The largest stress is at a support, where the stress of a continuum is singular and keeps "
                     "rising as the mesh is refined. Read the stress away from the supports instead.")
    return {"displacement": float(np.abs(solved.d).max()), "stress": float(pristine[away].max() if away.any() else pristine.max())}


def _vibration(model, checks, results, notes):
    analysis = model.described["analysis"]
    phi_k = model.phi(model.described.get("phi_k"))
    count = int(analysis.get("modes", 3))
    found = fem.vibration(model.body, model.supports, phi_k, count)
    for k, frequency in enumerate(found.frequencies, 1):
        _result(results, f"frequency {k}", float(frequency), f"{frequency:,.5g} Hz")
    _rigid_checks(model, checks, phi_k=phi_k)
    return {"frequency": float(found.frequencies[0])}


def _transient(model, checks, results, notes):
    described, analysis = model.described, model.described["analysis"]
    duration = _number(analysis, "duration", "a time history")
    steps = int(analysis.get("steps", 200))
    phi_k, phi_c = model.phi(described.get("phi_k")), model.phi(described.get("phi_c"))
    changing = model.changes_in_time(described.get("phi_k")) or model.changes_in_time(described.get("phi_c"))
    limit = MAX_CHANGING_STEPS if changing else MAX_STEPS
    if not 1 <= steps <= limit:
        raise ProblemError(f"a time history here can take at most {limit:,} steps, got {steps:,}")
    pattern = model.force()
    time_law = analysis.get("load_in_time", 1.0)
    force = lambda t: pattern * float(evaluate(time_law, {"t": t}, model.parameters))
    H = model.rate_response()
    middle = model.station(model.shape.length / 2) * model.dim + (1 if model.dim > 1 else 0)
    out = fem.transient(model.body, force, model.supports, duration / steps, steps, phi_k=phi_k, phi_c=phi_c,
                        dissipation=H, probes=[middle])
    trace = out.probes[:, 0]
    _result(results, "largest displacement in time", float(np.abs(trace).max()), _mm(float(np.abs(trace).max())))
    _result(results, "displacement at the end", float(trace[-1]), _mm(float(trace[-1])))
    energy = out.energy
    _result(results, "external work", float(energy["external_work"][-1]), f"{energy['external_work'][-1]:.4g} J")
    _result(results, "energy dissipated", float(energy["dissipated"][-1]), f"{energy['dissipated'][-1]:.4g} J")
    _result(results, "energy released by the TSI", float(energy["released"][-1]), f"{energy['released'][-1]:.4g} J")
    leftover = energy["mechanical"] - energy["mechanical"][0] - energy["external_work"] + energy["dissipated"] + energy["released"]
    scale = max(float(np.abs(energy["mechanical"]).max()), float(np.abs(energy["external_work"]).max()), 1e-300)
    checks.append({"name": "energy balance, Eq. (18)", "status": _status(float(np.abs(leftover).max()) <= BALANCE * scale),
                   "detail": "mechanical energy = external work - dissipated - released, step by step"})
    _rigid_checks(model, checks, H=H, phi_c=phi_c if not callable(phi_c) else 0.0, phi_k=phi_k if not callable(phi_k) else 0.0)
    return {"displacement": float(np.abs(trace).max())}


READING_WORDS = {
    "A": "A: the stress the point carries, (1 − Φk)σ₀",
    "B": "B: the pristine stress at its strain, σ₀",
}


def _fatigue(model, checks, results, notes):
    described, analysis = model.described, model.described["analysis"]
    if described.get("dissipation"):
        raise ProblemError("fatigue here is for sigma_v0 = 0: the dissipation would need a time history of every cycle")
    if described.get("phi_k") not in (None, 0, 0.0):
        raise ProblemError("fatigue starts from its starting TSI and builds Phi_k itself: leave phi_k out")
    material = model.entropy_material()
    frequency = _number(analysis, "frequency", "a fatigue analysis")
    wanted = analysis.get("reading", "both")
    readings = {"both": ("A", "B"), "A": ("A",), "B": ("B",)}.get(wanted)
    if readings is None:
        raise ProblemError(f'unknown reading {wanted!r}: use "A", "B" or "both"')
    force = model.force()
    options = dict(max_cycles=float(analysis.get("max_cycles", 1e9)), max_seconds=FATIGUE_SECONDS)
    runs = {}
    model.fields["frequency"] = frequency
    stresses = []
    for reading in readings:
        source = fatigue.MicroPlasticSource(
            material, reading, seed=analysis.get("seed"), critical=float(analysis.get("critical", entropy.PAPER_CRITICAL)),
            macro_yield=model.macro_yield or math.inf,
        )
        run = fatigue.fatigue(model.body, force, model.supports, source, frequency, **options)
        runs[reading] = run
        index, carried = run["final"]["phi_k"], model.body.equivalent_stress(run["final"]["carried"])
        model.fields["maps"][f"TSI, reading {reading}"] = index
        model.fields["maps"][f"carried stress amplitude (equivalent), reading {reading}"] = carried
        model.fields["histories"][f"largest TSI, reading {reading}"] = (
            np.array([h["cycles"] for h in run["history"]]), np.array([h["max_index"] for h in run["history"]]))
        model.fields["along"].append((f"Largest TSI, reading {reading}", index, _tsi))
        stresses.append((f"Largest carried stress at the end, reading {reading}", carried, _mpa))
        last = run["history"][-1]
        life = run["cycles_to_failure"]
        shown = f"{life:,.0f} cycles" if life is not None else f"no crack ({run['run_out_reason']})"
        _result(results, f"cycles to crack initiation, reading {reading}", life, shown)
        where = run["failed_at"]
        if where is not None:
            # as many coordinates as the body has: a crack in a bar of one dimension has only its x
            place = ", ".join(f"{axis} = {c * 1e3:.3g} mm" for axis, c in zip("xyz", where))
            _result(results, f"where the crack starts, reading {reading}", [float(c) for c in where], place)
        _result(results, f"largest TSI, reading {reading}", last["max_index"], f"{last['max_index']:.3g}")
        _result(results, f"largest carried stress at the end, reading {reading}", last["max_carried"], _mpa(last["max_carried"]))
        _result(results, f"temperature at the end, reading {reading}", last["temperature"], f"{last['temperature']:.1f} K")
        if life is not None:
            start = run["history"][0]["max_carried" if reading == "A" else "max_pristine"]
            notes.append(f"Under reading {reading} the life answers strongly to the stress: at {_mpa(start)}, "
                         f"1% more stress takes about {start / (start - material.micro_yield):.1f}% off the life.")
        if run["beyond_yield"]:
            notes.append(f"Under reading {reading} the driving stress passes the macroscopic yield stress, "
                         "where the paper's elastic assumption ends.")
    model.fields["along"] += stresses
    if any(isinstance(load, dict) and load.get("type") == "end moment" for load in described.get("loads", [])):
        notes.append("End moments are held as a fixed pattern of stress on the end sections, which cannot shed load "
                     "as the TSI rises, so the TSI right at the ends depends on the mesh; trust the span, not the ends.")
    if analysis.get("seed") is None:
        notes.append("The starting TSI is fitted so that 300 MPa axially gives the paper's 1.4×10⁵ cycles: "
                     f"{fatigue.SEEDS['A']:.4g} for reading A and {fatigue.SEEDS['B']:.4g} for reading B.")
    notes.append("The steady response to the load keeps inertia exactly, (Kk − ω²M)D = F, and the TSI is taken "
                 "forward in blocks of cycles.")
    solved = fem.static(model.body, force, model.supports, phi_k=0.0)
    _equilibrium_check(model, force, solved, checks)
    _rigid_checks(model, checks)
    return {"stress": float(_peaks(model, solved.d, 0.0)[0].max())}


def _straight_line(stresses, lives):
    """S = a + b log10 N through the lives that ended in a crack, by least squares: (a, b), or None."""
    pairs = [(s, n) for s, n in zip(stresses, lives) if n is not None]
    if len(pairs) < 2:
        return None
    slope, intercept = np.polyfit(np.log10([n for _, n in pairs]), [s for s, _ in pairs], 1)
    return float(intercept), float(slope)


def _sn_curve(model, checks, results, notes):
    """Stress amplitude against cycles to crack initiation: fatigue at each amplitude in turn, pulled along the axis."""
    described, analysis = model.described, model.described["analysis"]
    if described.get("dissipation") or described.get("phi_k") not in (None, 0, 0.0):
        raise ProblemError("an S-N curve starts each run from its starting TSI with no dissipation: leave phi_k and "
                           "dissipation out")
    if any(not isinstance(load, dict) or load.get("type") != "axial" for load in described.get("loads") or []):
        raise ProblemError("an S-N curve pulls the specimen along its axis at each stress amplitude: leave the loads out")
    material = model.entropy_material()
    frequency = _number(analysis, "frequency", "an S-N curve")
    amplitudes = analysis.get("amplitudes", SN_AMPLITUDES)
    if not isinstance(amplitudes, (list, tuple)) or not 2 <= len(amplitudes) <= 20 or not all(
            isinstance(a, (int, float)) and not isinstance(a, bool) and a > 0 for a in amplitudes):
        raise ProblemError("the amplitudes of an S-N curve are 2 to 20 stress amplitudes in Pa, each above zero")
    amplitudes = sorted((float(a) for a in amplitudes), reverse=True)
    wanted = analysis.get("reading", "both")
    readings = {"both": ("A", "B"), "A": ("A",), "B": ("B",)}.get(wanted)
    if readings is None:
        raise ProblemError(f'unknown reading {wanted!r}: use "A", "B" or "both"')
    area = model.shape.area
    unit = model.axial_force(1.0)  # f_ext of 1 N along the axis
    began = time.monotonic()
    lives = {reading: [] for reading in readings}
    stopped = []
    for amplitude in amplitudes:
        for reading in readings:
            left = SN_SECONDS - (time.monotonic() - began)
            if left <= 0:
                lives[reading].append(None)
                stopped.append(amplitude)
                continue
            source = fatigue.MicroPlasticSource(
                material, reading, seed=analysis.get("seed"),
                critical=float(analysis.get("critical", entropy.PAPER_CRITICAL)), macro_yield=model.macro_yield or math.inf)
            run = fatigue.fatigue(model.body, unit * amplitude * area, model.supports, source, frequency,
                                  max_cycles=float(analysis.get("max_cycles", 1e11)), max_seconds=min(FATIGUE_SECONDS, left))
            if run["cycles_to_failure"] is None and "time limit" in (run["run_out_reason"] or ""):
                stopped.append(amplitude)
            lives[reading].append(run["cycles_to_failure"])
    endurance = material.micro_yield
    fits = {reading: _straight_line(amplitudes, lives[reading]) for reading in readings}
    model.fields["sn"] = {"amplitudes": amplitudes, "lives": lives, "endurance": endurance, "fits": fits,
                          "frequency": frequency, "reference": fatigue_tests.for_test((described.get("material") or {}).get("name"), frequency)}
    _result(results, "endurance limit: the micro yield stress, below which no point degrades", endurance, _mpa(endurance))
    for reading, fit in fits.items():
        if fit is None:
            continue
        a, b = fit
        knee = 10 ** ((endurance - a) / b)
        _result(results, f"straight line through the lives, reading {reading}", [a, b],
                f"S = {_mpa(a)} − {_mpa(-b)} × log₁₀ N")
        _result(results, f"knee of that line at the endurance limit, reading {reading}", knee, f"{knee:,.3g} cycles")
    if stopped:
        notes.append(f"The time allowed for the curve ran out: amplitudes from {_mpa(max(stopped))} down show no crack "
                     "because they were not run to the end. A one-dimensional bar runs each amplitude in well under a second.")
    notes.append("Each amplitude is a fully reversed pull along the axis, the stress the same over the section, as in the "
                 "tension-compression tests of Lee & Basaran (2022).")
    if model.fields["sn"]["reference"]:
        notes.append("The drawing of this curve also shows the tests of Torabian et al. (2017), read off Lee & Basaran "
                     "(2022), Fig. 17, and so approximate, and the three lives that paper prints in Section 4, p. 9.")
    solved = fem.static(model.body, unit * amplitudes[0] * area, model.supports, phi_k=0.0)
    _equilibrium_check(model, unit * amplitudes[0] * area, solved, checks)
    _rigid_checks(model, checks)
    return {"stress": float(_peaks(model, solved.d, 0.0)[0].max())}


def _sn_table(model):
    """Stress amplitude against cycles to crack initiation, as the S-N curve has them."""
    sn = model.fields.get("sn")
    if not sn:
        return []
    readings = list(sn["lives"])
    lines = ["", "**Stress amplitude against cycles to crack initiation**", "",
             "| Stress amplitude | " + " | ".join(f"Cycles, reading {r}" for r in readings) + " |",
             "|---" * (len(readings) + 1) + "|"]
    for k, amplitude in enumerate(sn["amplitudes"]):
        shown = [f"{sn['lives'][r][k]:,.0f}" if sn["lives"][r][k] is not None else "no crack" for r in readings]
        lines.append(f"| {_mpa(amplitude)} | " + " | ".join(shown) + " |")
    return lines


_ANALYSES = {"static": _static, "vibration": _vibration, "transient": _transient, "fatigue": _fatigue,
             "sn_curve": _sn_curve}


def _mesh_check(described, division, first, solver, checks):
    """The same problem on a finer mesh. A check not run is reported as skipped, never as a pass."""
    finer = division.finer()
    if finer.unknowns() > MAX_UNKNOWNS:
        checks.append({"name": "finer mesh", "status": "skipped", "detail": "a finer mesh would not fit on this machine"})
        return
    if solver in (_fatigue, _sn_curve):
        model = Model(described, finer)
        force = model.force() if solver is _fatigue else model.axial_force(
            max((described["analysis"].get("amplitudes") or SN_AMPLITUDES)) * model.shape.area)
        solved = fem.static(model.body, force, model.supports, phi_k=0.0)
        second = {"stress": float(_peaks(model, solved.d, 0.0)[0].max())}
    else:
        second = solver(Model(described, finer), [], [], [])
    changes = {name: abs(second[name] / first[name] - 1) for name in first if first[name]}
    limits = {"displacement": MESH_DISPLACEMENT, "frequency": MESH_DISPLACEMENT,
              "stress": MESH_FATIGUE_STRESS if solver in (_fatigue, _sn_curve) else MESH_STRESS}
    ok = all(change <= limits[name] for name, change in changes.items())
    detail = ", ".join(f"{name} moves {100 * change:.2f}%" for name, change in changes.items())
    checks.append({"name": "finer mesh", "status": _status(ok), "detail": f"on {finer.along} by {finer.across}: {detail}"})


def _solved_equation(model, analysis):
    kinds = {
        "static": "with no motion, Kk d = fext",
        "vibration": "without load, Kk φ = ω²M φ",
        "transient": "through time",
        "fatigue": "under a fully reversed load, with Φk built up by the entropy of Lee & Basaran (2022)",
        "sn_curve": "under a fully reversed pull along the axis at each stress amplitude in turn, with Φk built up by "
                    "the entropy of Lee & Basaran (2022)",
    }
    linear = bool(model.described.get("dissipation"))
    number = "Formulation, Eq. (17)" if linear else "Formulation, Eq. (14)"
    words = f"{number}, {kinds[analysis]}."
    if not linear:
        words += " Φc = 0 and σv,0 = 0: no dissipative stress."
    return words


_MATERIAL_KEYS = {"E", "nu", "density", "micro_yield", "hardening_modulus", "defect_fraction", "specific_heat",
                  "thermal_time", "molar_mass"}


def _plain(text):
    """A formula as text a chat can show: a star would start emphasis."""
    return str(text).replace("**", "^").replace("*", "·")


def _values_table(model):
    described, shape = model.described, model.shape
    sources = described.get("sources") or {}
    rows = [("Length", _mm(shape.length), "length")]
    if shape.kind == "round bar":
        rows.append(("Diameter", _mm(shape.height), "diameter"))
    elif shape.kind == "rectangular bar":
        rows += [("Height", _mm(shape.height), "height"), ("Width", _mm(shape.width), "width")]
    elif shape.kind == "pipe":
        rows += [("Outer diameter", _mm(shape.height), "outer_diameter"), ("Wall thickness", _mm(shape.thickness), "thickness")]
    else:
        rows.append(("Area", f"{shape.area:.4g} m²", "area"))
    rows.append(("Elastic modulus E", f"{model.values['elastic_modulus'] / 1e9:.4g} GPa", "E"))
    if "poisson_ratio" in model.values:
        rows.append(("Poisson's ratio ν", f"{model.values['poisson_ratio']:.3g}", "nu"))
    rows.append(("Density ρ₀", f"{model.values['density']:.5g} kg/m³", "density"))
    for key, word in (("phi_k", "Φk"), ("phi_c", "Φc")):
        if described.get(key) not in (None, 0, 0.0):
            rows.append((word, _plain(described[key]), key))
    for name, value in (described.get("parameters") or {}).items():
        rows.append((name, _plain(value), name))
    if (described.get("analysis") or {}).get("type") in ("fatigue", "sn_curve"):
        v = model.values
        rows += [
            ("Micro yield stress", _mpa(v["micro_yield"]), "micro_yield"),
            ("Hardening modulus", _mpa(v["hardening_modulus"]), "hardening_modulus"),
            ("Defect fraction fv", f"{v['defect_fraction']:.3g}", "defect_fraction"),
            ("Specific heat", f"{v['specific_heat']:.4g} J/(kg K)", "specific_heat"),
            ("Thermal time", f"{v['thermal_time']:.4g} s", "thermal_time"),
            ("Molar mass", f"{v['molar_mass']:.5g} kg/mol", "molar_mass"),
        ]
    for load in described.get("loads") or []:
        words = ", ".join(f"{k} {v}" for k, v in load.items() if k != "type")
        rows.append((f"Load: {load.get('type')}", words, load))
    material = described.get("material") or {}
    held, exceptions = _HELD_IN.get(material.get("name"), (None, {}))

    def origin(key):
        if isinstance(key, dict):  # a load: the source of its type, or of each of its values that has one
            named = [f"{k}: {sources[k]}" for k in key if k != "type" and k in sources]
            return sources.get(str(key.get("type"))) or "; ".join(named) or "the request"
        if key in sources:
            return sources[key]
        if held and key in _MATERIAL_KEYS and key not in material:
            return exceptions.get(key, held)
        return "the request"

    lines = ["| Quantity | Value | From |", "|---|---|---|"]
    lines += [f"| {name} | {value} | {origin(key)} |" for name, value, key in rows]
    return lines


def _span_table(model):
    """The values along the span, so that a distribution is read from the solution and never filled in."""
    columns = model.fields["along"]
    if not columns:
        return []
    length = model.shape.length
    found = [along_the_span(model.body.points, values, length) for _, values, _ in columns]
    half = 0.5 * length / (SPAN_STATIONS - 1)
    lines = ["", f"**Along the span**: at each station, the largest value over the section within {_mm(half)} "
             "either side.", "", "| x | " + " | ".join(name for name, _, _ in columns) + " |",
             "|---" * (len(columns) + 1) + "|"]
    for k, (x, _) in enumerate(found[0]):
        lines.append(f"| {_mm(x)} | " + " | ".join(show(at[k][1]) for (_, _, show), at in zip(columns, found)) + " |")
    return lines


def _report(model, analysis, results, checks, notes, passed):
    title = model.described.get("title") or "UMT finite element solution"
    lines = [f"**{title}**", ""]
    if passed:
        lines.append("**Checked: every check below that ran has passed.**")
    else:
        failed = ", ".join(c["name"] for c in checks if c["status"] == "fail")
        lines.append(f"**NOT VERIFIED: {failed} failed. Do not rely on these numbers.**")
    supports = model.described.get("supports")
    supported_from = (model.described.get("sources") or {}).get("supports")
    lines += ["", f"**Solved:** {_solved_equation(model, analysis)}",
              f"**Supports:** {supports if isinstance(supports, str) else 'as listed'}"
              + (f" (from {supported_from})." if supported_from else "."),
              f"**Mesh:** {model.division.describe()}; {model.body.ndof:,} unknowns.", ""]
    if analysis in ("fatigue", "sn_curve"):
        lines += ["**Driving stress of each reading.** " + "; ".join(READING_WORDS.values()) + ".", ""]
    lines += ["**Results**", "", "| Quantity | Value |", "|---|---|"]
    lines += [f"| {r['name'][0].upper() + r['name'][1:]} | {r['shown']} |" for r in results]
    lines += _sn_table(model)
    lines += _span_table(model)
    lines += ["", "**Values used**", ""] + _values_table(model)
    lines += ["", "**Checks**", "", "| Check | Status | Detail |", "|---|---|---|"]
    lines += [f"| {c['name'][0].upper() + c['name'][1:]} | {c['status'].upper()} | {c['detail']} |" for c in checks]
    if notes:
        lines += ["", "**Notes**", ""] + [f"- {note}" for note in notes]
    return "\n".join(lines)


def _build(described):
    analysis = (described.get("analysis") or {}).get("type", "static")
    solver = _ANALYSES.get(analysis)
    if solver is None:
        raise ProblemError(f"unknown analysis {analysis!r}: use {', '.join(_ANALYSES)} or vacancy_entropy")
    shape = Shape.read(described.get("shape"))
    division = Division.read(shape, described.get("model", shape.default_model()), described.get("mesh"))
    return analysis, solver, division, Model(described, division)


def _vacancy_temperatures(described):
    """(mechanisms, temperatures) of a curve of vacancy entropy against temperature, or ProblemError why not."""
    if (described.get("material") or {}).get("name", "DP600") != "DP600":
        raise ProblemError("the entropy of vacancies takes the values of Lee & Basaran (2022), Table 1, for steel: "
                           'give "material": {"name": "DP600"}')
    analysis = described["analysis"]
    wanted = analysis.get("mechanism", "both")
    mechanisms = {"both": ("configurational", "vibrational")}.get(wanted, (wanted,))
    if any(m not in vacancy_entropy.MECHANISMS for m in mechanisms):
        raise ProblemError(f'unknown mechanism {wanted!r}: use "configurational", "vibrational" or "both"')
    start, end = float(analysis.get("from", vacancy_entropy.ROOM)), float(analysis.get("to", 398.0))
    if not 0 < start < end:
        raise ProblemError("the temperatures run from a lower one to a higher one, in K, both above zero")
    return mechanisms, np.linspace(start, end, 101)


def _vacancy_entropy(described):
    """The entropy of the vacancies against temperature, as Lee & Basaran (2022) draw it in Figs. 2 and 3."""
    mechanisms, T = _vacancy_temperatures(described)
    series = {f"{m} entropy": vacancy_entropy.MECHANISMS[m](T, T[0]) for m in mechanisms}
    title = described.get("title") or "Entropy of the vacancies against temperature"
    entropy = lambda value: f"{value:.3g} J K⁻¹ m⁻³"
    results = [{"name": f"{name} at {T[-1]:g} K, from {T[0]:g} K", "value": float(values[-1]), "shown": entropy(values[-1])}
               for name, values in series.items()]
    results += [{"name": f"equilibrium vacancy concentration at {t:g} K", "value": float(vacancy_entropy.concentration(t)),
                 "shown": f"{vacancy_entropy.concentration(t):.3g}"} for t in (T[0], T[-1])]
    printed = {t: (float(vacancy_entropy.concentration(t)), c) for t, c in vacancy_entropy.PRINTED_CONCENTRATIONS.items()}
    ok = all(abs(found / given - 1) < 0.01 for found, given in printed.values())
    checks = [{"name": "the vacancy concentrations of Eq. (14)", "status": _status(ok),
               "detail": "; ".join(f"{found:.3g} at {t:g} K, printed {given:.3g}" for t, (found, given) in printed.items())},
              {"name": "independent review by a second model", "status": "skipped",
               "detail": "SKIPPED: this result has not been reviewed by a second model"}]
    notes = [f"Table 3 of Lee & Basaran (2022) gives the configurational entropy as about "
             f"{vacancy_entropy.TABLE_3['configurational']:.0e} J K⁻¹ m⁻³ and the vibrational as about "
             f"{vacancy_entropy.TABLE_3['vibrational']:.0e}. Evaluated from its Eqs. (9), (11) and (13) with Table 1 as "
             f"printed, the changes from 298 K to 398 K are {entropy(vacancy_entropy.configurational(398.0))} and "
             f"{entropy(vacancy_entropy.vibrational(398.0))}, some sixty times more. The paper does not say what number "
             "of lattice sites or units its figures use, so these values follow the printed equations."]
    lines = [f"**{title}**", "", "**Checked: every check below that ran has passed.**" if ok else
             "**NOT VERIFIED: the vacancy concentrations of Eq. (14) failed. Do not rely on these numbers.**", "",
             "**Solved:** Lee & Basaran (2022), Eq. (13) for the equilibrium vacancy concentration, with Eq. (9) for "
             "the configurational and Eq. (11) for the vibrational entropy, each measured from the lowest temperature.",
             "", "**Results**", "", "| Quantity | Value |", "|---|---|"]
    lines += [f"| {r['name'][0].upper() + r['name'][1:]} | {r['shown']} |" for r in results]
    lines += ["", "**Against temperature**", "", "| Temperature | " + " | ".join(n.capitalize() for n in series) + " |",
              "|---" * (len(series) + 1) + "|"]
    for k in range(0, len(T), 10):
        lines.append(f"| {T[k]:.4g} K | " + " | ".join(entropy(v[k]) for v in series.values()) + " |")
    lines += ["", "**Values used**", "", "| Quantity | Value | From |", "|---|---|---|"]
    lines += [f"| {name} | {value} | {vacancy_entropy.SOURCE} |" for name, value in vacancy_entropy.ROWS]
    lines += ["", "**Checks**", "", "| Check | Status | Detail |", "|---|---|---|"]
    lines += [f"| {c['name'][0].upper() + c['name'][1:]} | {c['status'].upper()} | {c['detail']} |" for c in checks]
    lines += ["", "**Notes**", ""] + [f"- {note}" for note in notes]
    fields = {"maps": {}, "histories": {},
              "curve": {"x": T, "x_label": "temperature (K)", "y_label": "entropy (J K⁻¹ m⁻³)", "series": series}}
    return {"passed": ok, "results": results, "checks": checks, "notes": notes, "fields": fields, "report": "\n".join(lines)}


def _solve(described):
    if (described.get("analysis") or {}).get("type") == "vacancy_entropy":
        return _vacancy_entropy(described)
    analysis, solver, division, model = _build(described)
    checks, results, notes = [], [], []
    first = solver(model, checks, results, notes)
    _mesh_check(described, division, first, solver, checks)
    checks.append({"name": "independent review by a second model", "status": "skipped",
                   "detail": "SKIPPED: this result has not been reviewed by a second model"})
    passed = not any(c["status"] == "fail" for c in checks)
    fields = {"points": model.body.points, "length": model.shape.length,
              **{name: value for name, value in model.fields.items() if name != "along"}}
    return {"passed": passed, "results": results, "checks": checks, "notes": notes, "fields": fields,
            "report": _report(model, analysis, results, checks, notes, passed)}


def cited_values(described):
    """(name, value, source) of every number in a description that "sources" names a source for."""
    found = []
    for name, source in (described.get("sources") or {}).items():
        for place in ("material", "parameters", "shape"):
            value = (described.get(place) or {}).get(name)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                found.append((name, float(value), str(source)))
                break
    return found


_UNSOLVABLE = (ProblemError, ValueError, TypeError, KeyError, AttributeError, ArithmeticError, RuntimeError)


def _read(problem):
    try:
        described = json.loads(problem) if isinstance(problem, str) else problem
    except json.JSONDecodeError as exc:
        raise ProblemError(f"the description could not be read: {exc}") from exc
    if not isinstance(described, dict):
        raise ProblemError("the description must be a set of named values")
    return described


def solve(problem):
    """Solve a description, a dict or JSON text.

    Returns the report, its checks and results, and "fields" for pictures: "points" (the
    Gauss points), "maps" (values at each of them), "histories" (the largest TSI against
    cycles, in fatigue) and "frequency"; or {"error": sentence}.
    """
    try:
        return _solve(_read(problem))
    except _UNSOLVABLE as exc:
        return {"error": str(exc)}


def check(problem):
    """None if a description can be set up as written, else the sentence why not.

    It builds the mesh, the supports and the loads, and solves nothing, so it takes
    a moment where a fatigue life can take minutes.
    """
    try:
        described = _read(problem)
        if (described.get("analysis") or {}).get("type") == "vacancy_entropy":
            _vacancy_temperatures(described)
            return None
        analysis, _, _, model = _build(described)
        if analysis == "sn_curve":  # it makes its own pull along the axis at each amplitude
            model.axial_force(1.0)
        else:
            model.force()
        if analysis in ("fatigue", "sn_curve"):
            model.entropy_material()
            _number(described["analysis"], "frequency", f"a {'fatigue analysis' if analysis == 'fatigue' else 'S-N curve'}")
    except _UNSOLVABLE as exc:
        return str(exc)
    return None

"""The terminal interface: it asks for every material parameter, the geometry of the beam,
its supports, its loads and the analysis, then solves and writes the results.

    python -m umt_beam                      # asks for everything
    python -m umt_beam --input inputs.json  # reruns a saved set of answers without asking
    python -m umt_beam --defaults           # takes every default (a quick demonstration)

Units are SI. A value may carry a prefixed unit: 200 GPa, 150 mm, 84.1 kJ/mol, 20 kN.
"""

import argparse
import datetime
import json
import math
import re
import sys
from pathlib import Path

from umt_beam import section as sections
from umt_beam.material import Microplastic, Pinning, Relaxation, SteelParameters, benchmark_parameters
from umt_beam.mesh import extrude, stations
from umt_beam.solver import Problem, SolverError, solve

PREFIXES = {
    "Pa": {"Pa": 1, "kPa": 1e3, "MPa": 1e6, "GPa": 1e9},
    "m": {"m": 1, "cm": 1e-2, "mm": 1e-3},
    "s": {"s": 1, "ms": 1e-3, "us": 1e-6},
    "N": {"N": 1, "kN": 1e3, "MN": 1e6},
    "N/m": {"N/m": 1, "kN/m": 1e3},
    "N m": {"N m": 1, "Nm": 1, "kN m": 1e3, "kNm": 1e3},
    "Pa s": {"Pa s": 1, "MPa s": 1e6, "GPa s": 1e9},
    "J/mol": {"J/mol": 1, "kJ/mol": 1e3},
    "kg/m^3": {"kg/m^3": 1},
    "K": {"K": 1},
    "kg/mol": {"kg/mol": 1, "g/mol": 1e-3},
    "W/m^3": {"W/m^3": 1},
    "Hz": {"Hz": 1},
    "m/s^2": {"m/s^2": 1},
}


class Prompter:
    """Asks one question at a time; Enter takes the default shown in brackets."""

    def __init__(self, ask=input, say=print, defaults=False):
        self.ask, self.say, self.defaults = ask, say, defaults

    def _raw(self, text, default):
        shown = f"{text} [{default}]: "
        if self.defaults:
            self.say(shown + str(default))
            return ""
        return self.ask(shown).strip()

    def number(self, text, default, unit="", low=None, high=None, integer=False, strict_low=False):
        label = f"{text} ({unit})" if unit else text
        while True:
            raw = self._raw(label, _show(default, unit))
            if raw == "":
                value = default
            else:
                try:
                    value = parse_number(raw, unit)
                except ValueError as exc:
                    self.say(f"  {exc}")
                    continue
            if integer:
                if value != int(value):
                    self.say("  enter a whole number")
                    continue
                value = int(value)
            if low is not None and (value < low or (strict_low and value == low)):
                self.say(f"  must be {'above' if strict_low else 'at least'} {low}")
                if self.defaults:
                    raise ValueError(f"default {default} for {text} is out of range")
                continue
            if high is not None and value > high:
                self.say(f"  must be at most {high}")
                continue
            return value

    def positive(self, text, default, unit=""):
        return self.number(text, default, unit, low=0, strict_low=True)

    def choice(self, text, options, default):
        """options: list of (value, description); returns the chosen value."""
        self.say(text)
        for i, (value, description) in enumerate(options, 1):
            self.say(f"  {i}. {description}")
        number = {v: i for i, (v, _) in enumerate(options, 1)}[default]
        while True:
            raw = self._raw("  choose", number)
            if raw == "":
                return default
            if raw.isdigit() and 1 <= int(raw) <= len(options):
                return options[int(raw) - 1][0]
            for value, description in options:
                if raw.lower() == str(value).lower():
                    return value
            self.say(f"  enter a number from 1 to {len(options)}")

    def yes(self, text, default=True):
        while True:
            raw = self._raw(text + " (y/n)", "y" if default else "n").lower()
            if raw == "":
                return default
            if raw in ("y", "yes"):
                return True
            if raw in ("n", "no"):
                return False
            self.say("  answer y or n")

    def text(self, text, default):
        raw = self._raw(text, default)
        return raw or default

    def pair(self, text, default, unit="m"):
        while True:
            raw = self._raw(f"{text} y, z ({unit})", f"{default[0]}, {default[1]}")
            if raw == "":
                return list(default)
            parts = [p for p in re.split(r"[,\s]+", raw) if p]
            try:
                if len(parts) != 2:
                    raise ValueError("enter two numbers: y, z")
                return [parse_number(parts[0], unit), parse_number(parts[1], unit)]
            except ValueError as exc:
                self.say(f"  {exc}")


def _show(value, unit):
    return f"{value:g}" if isinstance(value, (int, float)) else str(value)


def parse_number(raw, unit=""):
    """A number with an optional unit that has the expected dimension, e.g. '200 GPa'."""
    match = re.fullmatch(r"\s*([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)\s*(.*?)\s*", raw)
    if not match:
        raise ValueError(f"{raw!r} is not a number")
    value, suffix = float(match.group(1)), match.group(2)
    if not suffix:
        return value
    table = PREFIXES.get(unit, {unit: 1} if unit else {})
    for name, factor in table.items():
        if suffix.replace(" ", "") == name.replace(" ", ""):
            return value * factor
    allowed = ", ".join(table) or "no unit"
    raise ValueError(f"unit {suffix!r} not understood here; use {allowed}")


# ------------------------------------------------------------------ the questions

SECTION_CHOICES = [
    ("rectangle", "solid rectangle"),
    ("box", "hollow rectangle (box)"),
    ("circle", "solid circle"),
    ("tube", "circular hollow section (tube)"),
    ("I", "I-section (doubly symmetric)"),
    ("T", "T-section (flange on top)"),
    ("channel", "channel (C)"),
    ("angle", "angle (L)"),
    ("custom", "any polygon you enter, with holes if you like"),
]

DIMENSIONS = {
    "width": ("width (along z)", 0.1),
    "depth": ("depth (along y)", 0.2),
    "flange_width": ("flange width", 0.15),
    "flange_thickness": ("flange thickness", 0.012),
    "web_thickness": ("web thickness", 0.008),
    "diameter": ("outside diameter", 0.1),
    "thickness": ("wall thickness", 0.01),
}


def ask_geometry(q):
    q.say("\n--- Geometry: x runs along the beam, y is up, z is sideways ---")
    length = q.positive("Beam length", 2.0, "m")
    kind = q.choice("Cross-section:", SECTION_CHOICES, "I")
    spec = {"type": kind}
    if kind == "custom":
        n = q.number("Number of outline vertices", 4, integer=True, low=3)
        defaults = [(0, 0), (0, 0.1), (0.2, 0.1), (0.2, 0.0)]
        q.say("  enter the vertices in order around the outline")
        spec["outline"] = [q.pair(f"  vertex {i + 1}", defaults[i] if i < len(defaults) else (0, 0)) for i in range(n)]
        spec["holes"] = []
        for h in range(q.number("Number of holes", 0, integer=True, low=0)):
            m = q.number(f"  vertices of hole {h + 1}", 4, integer=True, low=3)
            spec["holes"].append([q.pair(f"    vertex {i + 1}", (0, 0)) for i in range(m)])
        thin = 0.25 * min(_extent(spec["outline"]))
    else:
        names = sections.SHAPES[kind][1]
        for name in names:
            label, default = DIMENSIONS[name]
            if kind == "angle" and name == "width":
                label, default = "horizontal leg length (along z)", 0.1
            if kind == "angle" and name == "depth":
                label, default = "vertical leg length (along y)", 0.1
            if kind == "box" and name == "flange_thickness":
                label = "top and bottom wall thickness"
            if kind == "box" and name == "web_thickness":
                label = "side wall thickness"
            if kind in ("I", "T", "channel") and name == "depth":
                default = 0.3
            spec[name] = q.positive(label, default, "m")
        thin = _thinnest(kind, spec)
    suggested = float(f"{thin:.2g}")
    q.say("  (the section mesh uses elements about this size; walls thinner than it get one element across)")
    spec["element_size"] = q.positive("Element size across the section", suggested, "m")
    along = max(4, math.ceil(length / (2.5 * spec["element_size"])))
    along = q.number("Elements along the length", min(along, 60), integer=True, low=1)
    shape = sections.build(spec)
    props = shape.properties()
    q.say(f"  section: {len(shape.quads)} cells, area {props['area']:.4g} m^2, I_z {props['I_z']:.4g} m^4, "
          f"I_y {props['I_y']:.4g} m^4")
    return {"length": length, "section": spec, "elements_along": along}


def _extent(points):
    import numpy as np
    p = np.asarray(points, float)
    return np.ptp(p, axis=0)


def _thinnest(kind, spec):
    if kind == "rectangle":
        return min(spec["width"], spec["depth"]) / 4
    if kind == "circle":
        return spec["diameter"] / 8
    if kind == "tube":
        return max(spec["thickness"], spec["diameter"] / 16)
    if kind == "angle":
        return max(spec["thickness"], max(spec["depth"], spec["width"]) / 10)
    walls = [spec[k] for k in ("flange_thickness", "web_thickness")]
    return max(min(walls), spec["depth"] / 10)


def ask_material(q):
    q.say("\n--- Material: the ferritic-steel law of the JMPS manuscript ---")
    q.say("  The defaults are the manuscript's illustrative benchmark (Table 3), not a fitted A36 card.")
    bench = benchmark_parameters()
    while True:
        m = {}
        m["E0"] = q.positive("Young's modulus E0", bench.E0, "Pa")
        m["nu"] = q.number("Poisson's ratio nu0", bench.nu, low=-0.99, high=0.499)
        m["rho0"] = q.positive("Density rho0", bench.rho0, "kg/m^3")
        m["temperature"] = q.positive("Temperature T (uniform, constant)", bench.temperature, "K")
        m["T_ref"] = q.positive("Reference temperature of the relaxation times", bench.T_ref, "K")
        m["molar_mass"] = q.positive("Molar mass M_s", bench.molar_mass, "kg/mol")
        m["phi_c0"] = q.number("Initial impulse index Phi_c", 0.0, low=0, high=0.999)
        m["phi_k0"] = q.number("Initial stiffness index Phi_k", 0.0, low=0, high=0.999)
        m["relaxation"] = []
        n = q.number("Number of relaxation branches (Snoek C/N, dislocation drag, ...)", len(bench.relaxation),
                     integer=True, low=0)
        for i in range(n):
            b = bench.relaxation[i] if i < len(bench.relaxation) else Relaxation(f"branch {i + 1}", 1e7, 0.1)
            q.say(f"  relaxation branch {i + 1}")
            m["relaxation"].append({
                "name": q.text("    name", b.name),
                "strength": q.positive("    strength mu_j", b.strength, "Pa"),
                "tau_ref": q.positive("    relaxation time at T_ref", b.tau_ref, "s"),
                "enthalpy": q.number("    activation enthalpy H_j", b.enthalpy, "J/mol", low=0),
                "exponent": q.number("    exponent q_j in tau = ... gk^q", b.exponent, low=0),
            })
        m["pinning"] = []
        n = q.number("Number of pinning branches (magnetic walls, dislocation breakaway, ...)", len(bench.pinning),
                     integer=True, low=0)
        for i in range(n):
            b = bench.pinning[i] if i < len(bench.pinning) else Pinning(f"pinning {i + 1}", 1e9, 1e3, 1e-5)
            q.say(f"  pinning branch {i + 1}")
            m["pinning"].append({
                "name": q.text("    name", b.name),
                "strength": q.positive("    strength G_l", b.strength, "Pa"),
                "threshold": q.number("    threshold r_l0", b.threshold, "Pa", low=0),
                "saturation": q.positive("    saturation strain Z_l", b.saturation),
                "exponent": q.number("    exponent q_l in r = r0 gk^q", b.exponent, low=0),
            })
        mp = bench.micro
        micro = {"enabled": q.yes("Microplasticity (localized slip at active sites)?", True)}
        if micro["enabled"]:
            micro["yield_stress"] = q.positive("    microscopic yield stress sigma_y", mp.yield_stress, "Pa")
            micro["hardening"] = q.number("    hardening H", mp.hardening, "Pa", low=0)
            micro["f_max"] = q.number("    largest active fraction f_max", mp.f_max, low=0, high=0.999, strict_low=True)
            micro["seed"] = q.number("    seed fraction a0", mp.seed, low=0, high=1, strict_low=True)
            micro["activation"] = q.choice("    activation of new sites:", [
                ("seeded", "seeded: f = f_max [a0 + (1 - a0) Phi_k]"), ("fixed", "fixed: f = f_max a0")], "seeded")
        m["micro"] = micro
        m["eta_lattice"] = q.number("Lattice viscosity eta_lat (Eq. 47)", 0.0, "Pa s", low=0)
        m["eta_eddy"] = q.number("Eddy-current viscosity eta_eddy (Eq. 40)", 0.0, "Pa s", low=0)
        m["reaction_power"] = q.number("Structural reaction power D_chi", 0.0, "W/m^3", low=0)
        try:
            parameters(m)
            return m
        except ValueError as exc:
            q.say(f"\n  These parameters are not admissible: {exc}\n  Please enter the material again.")
            if q.defaults:
                raise


def parameters(m):
    micro = m["micro"]
    return SteelParameters(
        E0=m["E0"], nu=m["nu"], rho0=m["rho0"], temperature=m["temperature"], T_ref=m["T_ref"],
        molar_mass=m["molar_mass"], phi_c0=m["phi_c0"], phi_k0=m["phi_k0"],
        relaxation=[Relaxation(**b) for b in m["relaxation"]],
        pinning=[Pinning(**b) for b in m["pinning"]],
        micro=Microplastic(**micro) if micro.get("enabled") else Microplastic(enabled=False),
        eta_lattice=m["eta_lattice"], eta_eddy=m["eta_eddy"], reaction_power=m["reaction_power"],
    ).validate()


SUPPORT_CHOICES = [
    ("cantilever", "cantilever: fixed at x = 0, free at the far end"),
    ("simple", "simply supported: pinned at x = 0, roller at x = L"),
    ("fixed-fixed", "fixed at both ends"),
    ("propped", "propped cantilever: fixed at x = 0, roller at x = L"),
    ("custom", "supports where you choose"),
    ("free", "no supports (free body; dynamic analysis only)"),
]


def ask_supports(q, length):
    q.say("\n--- Supports ---")
    q.say("  fixed: every displacement of the section held; pinned: y and z held over the section and x at its")
    q.say("  centre, so the section turns freely; roller: y and z held, x free")
    kind = q.choice("Supports:", SUPPORT_CHOICES, "cantilever")
    preset = {"cantilever": [(0.0, "fixed")], "simple": [(0.0, "pinned"), (length, "roller")],
              "fixed-fixed": [(0.0, "fixed"), (length, "fixed")], "propped": [(0.0, "fixed"), (length, "roller")],
              "free": []}
    if kind != "custom":
        return kind, [{"x": x, "type": t} for x, t in preset[kind]]
    out = []
    for i in range(q.number("Number of supports", 2, integer=True, low=1)):
        x = q.number(f"  support {i + 1} at x", 0.0 if i == 0 else length, "m", low=0, high=length)
        t = q.choice(f"  support {i + 1} type:", [("fixed", "fixed"), ("pinned", "pinned"), ("roller", "roller")],
                     "pinned" if i == 0 else "roller")
        out.append({"x": x, "type": t})
    return kind, out


LOAD_CHOICES = [
    ("point", "force at a section (Fx, Fy, Fz), through the centroid"),
    ("line", "force per unit length over a stretch of the beam"),
    ("moment", "moment at a section (Mx twists, My and Mz bend)"),
    ("gravity", "the beam's own weight"),
]

TIME_CHOICES = [
    ("constant", "constant: full value at every time"),
    ("ramp", "ramp: rises linearly to full value at t_ramp, then holds"),
    ("harmonic", "harmonic: sin(2 pi f t)"),
    ("half_sine", "half-sine pulse of duration t_d (an impact)"),
    ("triangle", "triangular pulse of duration t_d"),
    ("rectangle", "rectangular pulse of duration t_d"),
    ("table", "table of (time, factor) pairs"),
]


def ask_loads(q, length, support_kind):
    q.say("\n--- Loads (each is multiplied by its time function) ---")
    loads = []
    tip = length if support_kind in ("cantilever", "free") else length / 2
    for i in range(q.number("Number of loads", 1, integer=True, low=0)):
        q.say(f"Load {i + 1}")
        kind = q.choice("  kind:", LOAD_CHOICES, "point")
        load = {"kind": kind}
        if kind == "point":
            load["x"] = q.number("    at x", tip, "m", low=0, high=length)
            load["force"] = [q.number(f"    F{c}", -10000.0 if c == "y" else 0.0, "N") for c in "xyz"]
        elif kind == "line":
            load["x1"] = q.number("    from x1", 0.0, "m", low=0, high=length)
            load["x2"] = q.number("    to x2", length, "m", low=load["x1"], high=length, strict_low=True)
            load["force_per_length"] = [q.number(f"    q{c}", -5000.0 if c == "y" else 0.0, "N/m") for c in "xyz"]
        elif kind == "moment":
            load["x"] = q.number("    at x", tip, "m", low=0, high=length)
            load["moment"] = [q.number(f"    M{c}", 0.0 if c != "z" else 1000.0, "N m") for c in "xyz"]
        else:
            load["g"] = q.positive("    gravitational acceleration", 9.81, "m/s^2")
            load["direction"] = [0, -1, 0]
        load["time"] = ask_time(q)
        if kind != "gravity":
            load["convention"] = q.choice("    impulse convention (spec Section 2):", [
                ("physical", "physical: the transmitted traction itself"),
                ("reference", "reference: transmits gc times this load (spec Eq. 3)")], "physical")
        loads.append(load)
    return loads


def ask_time(q):
    kind = q.choice("    time function:", TIME_CHOICES, "ramp")
    spec = {"type": kind}
    if kind == "ramp":
        spec["t_ramp"] = q.number("      t_ramp", 0.5, "s", low=0)
    elif kind == "harmonic":
        spec["frequency"] = q.positive("      frequency f", 50.0, "Hz")
    elif kind in ("half_sine", "triangle", "rectangle"):
        spec["t_d"] = q.positive("      duration t_d", 1e-3, "s")
    elif kind == "table":
        n = q.number("      number of points", 3, integer=True, low=2)
        spec["times"], spec["values"] = [], []
        for i in range(n):
            spec["times"].append(q.number(f"      time {i + 1}", float(i), "s",
                                          low=spec["times"][-1] if spec["times"] else None,
                                          strict_low=bool(spec["times"])))
            spec["values"].append(q.number(f"      factor {i + 1}", 1.0 if i else 0.0))
    return spec


def ask_analysis(q, support_kind):
    q.say("\n--- Analysis ---")
    options = [("static", "static: loads stepped through time without inertia (relaxation still runs)"),
               ("dynamic", "dynamic: implicit Newmark with the consistent mass")]
    kind = q.choice("Analysis:", options, "dynamic" if support_kind == "free" else "static")
    if kind == "static" and support_kind == "free":
        q.say("  a free body has no static solution; using a dynamic analysis")
        kind = "dynamic"
    a = {"type": kind}
    if kind == "static":
        a["duration"] = q.positive("Duration", 1.0, "s")
        a["steps"] = q.number("Number of steps", 10, integer=True, low=1)
    else:
        a["initial"] = q.choice("Initial condition:", [
            ("rest", "at rest, unloaded"),
            ("release", "held still under the loads, then released at t = 0 (free vibration)")], "rest")
        a["dt"] = q.positive("Time step dt", 1e-4, "s")
        a["steps"] = q.number("Number of steps", 200, integer=True, low=1)
        a["beta"] = q.positive("Newmark beta", 0.25)
        a["gamma"] = q.number("Newmark gamma (0.5 keeps second order)", 0.5, low=0.5)
    a["tangent"] = q.choice("Tangent:", [
        ("modified", "reuse the factorised tangent while it converges (fast)"),
        ("full", "fresh consistent tangent at every iteration")], "modified")
    a["tolerance"] = q.positive("Residual tolerance (relative)", 1e-8)
    return a


def ask_output(q, length, support_kind):
    q.say("\n--- Output ---")
    tip = length if support_kind in ("cantilever", "free") else length / 2
    x = q.number("Monitor point x (its displacement is plotted over time)", tip, "m", low=0, high=length)
    y = q.number("Monitor point y", 0.0, "m")
    z = q.number("Monitor point z", 0.0, "m")
    folder = q.text("Results folder", f"umt_beam_results/run-{datetime.datetime.now():%Y%m%d-%H%M%S}")
    return {"monitor": [x, y, z], "folder": folder}


def ask_everything(q):
    q.say("UMT 3-D beam: Galerkin finite elements (20-node hexahedra) for a beam of any cross-section,")
    q.say("with the ferritic-steel material law of the JMPS manuscript. SI units; Enter takes the default.")
    geometry = ask_geometry(q)
    material = ask_material(q)
    support_kind, supports = ask_supports(q, geometry["length"])
    loads = ask_loads(q, geometry["length"], support_kind)
    analysis = ask_analysis(q, support_kind)
    output = ask_output(q, geometry["length"], support_kind)
    return {"geometry": geometry, "material": material, "supports": supports, "loads": loads,
            "analysis": analysis, "output": output}


# ------------------------------------------------------------------ building and running

def build(config):
    g = config["geometry"]
    length = float(g["length"])
    positions = [s["x"] for s in config["supports"]]
    for load in config["loads"]:
        positions += [load[k] for k in ("x", "x1", "x2") if k in load]
    monitor = config.get("output", {}).get("monitor")
    if monitor is not None:
        positions.append(monitor[0])
    shape = sections.build(g["section"])
    mesh = extrude(shape, stations(length, int(g["elements_along"]), positions))
    return Problem(mesh, parameters(config["material"]), config["supports"], config["loads"])


def run_config(config, say=print, write=True):
    problem = build(config)
    say(f"\nMesh: {len(problem.mesh.elements)} elements, {problem.model.ndof} unknowns, "
        f"{problem.model.gauss_count} Gauss points. Solving...")
    run = solve(problem, config["analysis"], config.get("output", {}).get("monitor"), say)
    if not write:
        return problem, run, None, []
    from umt_beam.output import write_all
    text, plots = write_all(config["output"]["folder"], config, problem, run)
    return problem, run, text, plots


def main(argv=None, ask=input, say=print):
    parser = argparse.ArgumentParser(prog="python -m umt_beam", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input", help="rerun the answers saved in an inputs.json, without asking")
    parser.add_argument("--defaults", action="store_true", help="take every default without asking")
    parser.add_argument("--output", help="results folder (overrides the saved one)")
    args = parser.parse_args(argv)
    if args.input:
        config = json.loads(Path(args.input).read_text())
    else:
        q = Prompter(ask, say, defaults=args.defaults)
        config = ask_everything(q)
        if not args.defaults and not q.yes("\nRun the analysis now?", True):
            path = Path(config["output"]["folder"])
            path.mkdir(parents=True, exist_ok=True)
            (path / "inputs.json").write_text(json.dumps(config, indent=2))
            say(f"Saved the answers to {path / 'inputs.json'}")
            return 0
    if args.output:
        config["output"]["folder"] = args.output
    try:
        _, _, text, plots = run_config(config, say)
    except (SolverError, ValueError) as exc:
        say(f"\nThe analysis stopped: {exc}")
        return 1
    say("\n" + text)
    say(f"Results are in {Path(config['output']['folder']).resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

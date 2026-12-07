"""Loads on the beam and their variation in time.

Every load is a resultant placed on the body:

- "point": a force (Fx, Fy, Fz) at station x, spread uniformly over the section there, so
  that it acts through the centroid;
- "moment": a moment (Mx, My, Mz) at station x: Mx twists (traction around the centroid),
  My and Mz bend (normal traction linear in y and z, with no net force);
- "line": a force per unit length (qx, qy, qz) from x1 to x2, as a body force q/A;
- "gravity": the body's own weight, rho0 g along a direction.

Each load carries a time function and an impulse convention (spec Section 2). A
"physical" load is the transmitted traction itself. A "reference" load is a reference
impulse channel: it transmits t_phys = gc t_ref (spec Eq. 3), with gc the mean impulse
integrity of the elements it acts on, taken from the committed state of the step.
"""

import math

import numpy as np

TIME_FUNCTIONS = {
    "constant": "full value at every time",
    "ramp": "rises linearly from 0 to full value at t_ramp, then holds",
    "harmonic": "sin(2 pi f t)",
    "half_sine": "a half-sine pulse sin(pi t / t_d) for t <= t_d, then zero",
    "triangle": "rises to full value at t_d/2 and back to zero at t_d",
    "rectangle": "full value for t <= t_d, then zero",
    "table": "linear between (time, factor) pairs; holds the last factor",
}


def time_factor(spec, t):
    kind = spec.get("type", "constant")
    if kind == "constant":
        return 1.0
    if kind == "ramp":
        return min(t / spec["t_ramp"], 1.0) if spec["t_ramp"] > 0 else 1.0
    if kind == "harmonic":
        return math.sin(2 * math.pi * spec["frequency"] * t + spec.get("phase", 0.0))
    if kind == "half_sine":
        return math.sin(math.pi * t / spec["t_d"]) if 0 <= t <= spec["t_d"] else 0.0
    if kind == "triangle":
        td = spec["t_d"]
        return max(0.0, 1 - abs(2 * t / td - 1)) if 0 <= t <= td else 0.0
    if kind == "rectangle":
        return 1.0 if 0 <= t <= spec["t_d"] else 0.0
    if kind == "table":
        times, values = np.asarray(spec["times"], float), np.asarray(spec["values"], float)
        return float(np.interp(t, times, values, left=values[0], right=values[-1]))
    raise ValueError(f"unknown time function {kind!r}")


def check_time_function(spec):
    kind = spec.get("type", "constant")
    if kind not in TIME_FUNCTIONS:
        raise ValueError(f"unknown time function {kind!r}")
    need = {"ramp": ["t_ramp"], "harmonic": ["frequency"], "half_sine": ["t_d"], "triangle": ["t_d"],
            "rectangle": ["t_d"], "table": ["times", "values"]}.get(kind, [])
    for key in need:
        if key not in spec:
            raise ValueError(f"time function {kind} needs {key}")
    if kind in ("half_sine", "triangle", "rectangle") and not spec["t_d"] > 0:
        raise ValueError("a pulse needs a positive duration t_d")
    if kind == "harmonic" and not spec["frequency"] > 0:
        raise ValueError("a harmonic load needs a positive frequency")
    if kind == "table":
        times = np.asarray(spec["times"], float)
        if len(times) < 2 or len(times) != len(spec["values"]) or np.any(np.diff(times) <= 0):
            raise ValueError("a table needs at least two increasing times, each with a factor")


class LoadSet:
    """Unit nodal vectors of the loads, scaled by their time functions and conventions."""

    def __init__(self, model, loads, section_properties, rho0):
        self.model = model
        mesh = model.mesh
        props = section_properties
        area = props["area"]
        self.items = []
        for i, load in enumerate(loads):
            kind = load["kind"]
            check_time_function(load.get("time", {"type": "constant"}))
            convention = load.get("convention", "physical")
            if convention not in ("physical", "reference"):
                raise ValueError(f"load {i + 1}: convention must be 'physical' or 'reference'")
            if kind == "point":
                k = mesh.station_index(load["x"])
                F = np.asarray(load["force"], float)
                vector = model.section_force(k, lambda yz, F=F: np.tile(F / area, (len(yz), 1)))
                elements, resultant = mesh.elements_at_station(k), F
            elif kind == "moment":
                k = mesh.station_index(load["x"])
                Mx, My, Mz = np.asarray(load["moment"], float)
                Iz, Iy, Iyz, J = props["I_z"], props["I_y"], props["I_yz"], props["polar"]
                # normal traction a y + b z with -int y t = Mz and int z t = My
                a, b = np.linalg.solve(np.array([[-Iz, -Iyz], [Iyz, Iy]]), np.array([Mz, My]))
                c = Mx / J

                def traction(yz, a=a, b=b, c=c):
                    y, z = yz[:, 0], yz[:, 1]
                    return np.column_stack([a * y + b * z, -c * z, c * y])

                vector = model.section_force(k, traction)
                elements, resultant = mesh.elements_at_station(k), np.zeros(3)
            elif kind == "line":
                x1, x2 = float(load["x1"]), float(load["x2"])
                if not x2 > x1:
                    raise ValueError(f"load {i + 1}: a line load needs x2 > x1")
                mesh.station_index(x1), mesh.station_index(x2)
                q = np.asarray(load["force_per_length"], float)
                elements = mesh.elements_between(x1, x2)
                vector = model.body_force(q / area, elements)
                resultant = q * (x2 - x1)
            elif kind == "gravity":
                direction = np.asarray(load.get("direction", [0, -1, 0]), float)
                direction = direction / np.linalg.norm(direction)
                elements = np.arange(len(mesh.elements))
                vector = model.body_force(rho0 * load.get("g", 9.81) * direction, elements)
                resultant = rho0 * load.get("g", 9.81) * direction * area * mesh.stations[-1]
                convention = "physical"
            else:
                raise ValueError(f"unknown load kind {kind!r}")
            self.items.append({"load": load, "vector": vector, "elements": elements, "resultant": resultant,
                               "convention": convention, "time": load.get("time", {"type": "constant"})})

    def gc_of(self, item, gc_points):
        """Mean impulse integrity of the elements a load acts on, from Gauss-point values."""
        gc = self.model.element_average(gc_points)
        w = self.model.w.sum(axis=1)
        e = item["elements"]
        return float((gc[e] * w[e]).sum() / w[e].sum())

    def at(self, t, gc_points, scale=None):
        """(f_ext,phys (ndof,), reference resultant (3,), transmitted resultant (3,)) at time t."""
        f = np.zeros(self.model.ndof)
        ref, trans = np.zeros(3), np.zeros(3)
        for item in self.items:
            factor = time_factor(item["time"], t) if scale is None else scale
            if factor == 0:
                continue
            g = self.gc_of(item, gc_points) if item["convention"] == "reference" else 1.0
            f += g * factor * item["vector"]
            if item["convention"] == "reference":
                ref += factor * item["resultant"]
                trans += g * factor * item["resultant"]
        return f, ref, trans

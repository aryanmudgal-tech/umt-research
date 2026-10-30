"""Solve one UMT finite element problem from a description in a file.

From the repository root:

    .venv/bin/python scripts/solve_umt.py problem.json

The file is the description that tools/umt/problem.py sets out. The report goes to
standard output. The exit code is 0 if every check that ran has passed, 1 if the
result is not verified, and 2 if the description could not be solved. Offline: no
model calls. For a body or a load that a description cannot say, call the solver
directly: tools/umt/fem.py takes any mesh, TSI field and dissipative response.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.umt import problem  # noqa: E402


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    out = problem.solve(Path(sys.argv[1]).read_text())
    if "error" in out:
        print(out["error"], file=sys.stderr)
        return 2
    print(out["report"])
    return 0 if out["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())

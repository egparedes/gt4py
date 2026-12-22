# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# ruff: noqa
"""Run the overlapping assignment 300 times per backend and count the distinct results."""

import sys

sys.path.insert(0, "gtir-probes")
from harness import *

D = "c⟨ IDimₕ: [0, 4[ ⟩"


def go(impl):
    prog = pparse(f"p(a) {{ a @ {D} ← as_fieldop(λ(x) → ·⟪IDimₕ→IDimₕ, -1⟫(x), {D})(a); }}")
    mk = lambda: fld([I], [-1], [9, 1, 2, 3, 4], "float64")
    prog.params[0].type = tt.from_value(mk())
    ex = IMPLS[impl].compile(
        prog, arguments.CompileTimeArgs.from_concrete(mk(), offset_provider={})
    )
    import collections

    c = collections.Counter()
    for _ in range(300):
        a = mk()
        ex(a, offset_provider={})
        c[str(a.asnumpy().tolist())] += 1
    return impl, dict(c)


if __name__ == "__main__":
    with mp.get_context("fork").Pool(4) as p:
        for r in p.map(go, ["roundtrip", "gtfn", "gtfn_notransf", "dace"]):
            print(*r)

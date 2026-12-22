# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# ruff: noqa
from harness import *

F = "float64"
f = lambda v, t=F, s=0, d=I: fld([d], [s], v, t)
D = "c⟨ IDimₕ: [0, 4[ ⟩"
cp = lambda src: f"out @ {D} ← as_fieldop(λ(x) → ·x, {D})({src});"
for c in (True, False):
    for ty in (np.bool_, bool):
        probe(
            f"if {ty.__module__}.{ty.__name__} {c}, both branches",
            f"p(c, a, b, out) {{ if (c) {{ {cp('a')} }} else {{ {cp('b')} }} }}",
            lambda c=c, ty=ty: ((ty(c), f([1, 2, 3, 4]), f([5, 6, 7, 8]), f([-1] * 4)), {}),
            ["gtir", "gtfn", "dace", "dace_noopt"],
        )
probe(
    "if False, empty else",
    f"p(c, a, out) {{ if (c) {{ {cp('a')} }} else {{ }} }}",
    lambda: ((np.bool_(False), f([1, 2, 3, 4]), f([-1] * 4)), {}),
    ["gtfn", "dace", "dace_noopt"],
)
probe(
    "if on comparison, else empty",
    f"p(n, a, out) {{ if (n > 3) {{ {cp('a')} }} else {{ }} }}",
    lambda: ((np.int32(1), f([1, 2, 3, 4]), f([-1] * 4)), {}),
    ["gtir", "gtfn", "dace", "dace_noopt"],
)
DV = "u⟨ Vertexₕ: [0, 3[ ⟩"


def m(tbl, skip=None):
    return lambda: ((fld([E], [0], [1, 2, 4], F), fld([V], [0], [0] * 3, F)), op(tbl, skip))


st = lambda e: f"p(a, out) {{ out @ {DV} ← as_fieldop(λ(x) → {e}, {DV})(a); }}"
probe("lift (fixed)", st("·⟪V2Eₒ, 0⟫((↑(λ(y) → ·y + 1.0))(x))"), m(full))
probe(
    "neighbors of lift", st("reduce(plus, 0.0)(neighbors(V2Eₒ, (↑(λ(y) → ·y + 1.0))(x)))"), m(full)
)
sw = "p(a, b) {{ {{a, b}} @ {0} ← {1}; }}".format
probe(
    "tuple swap (print both)",
    sw(D, f"as_fieldop(λ(x, y) → {{·y, ·x}}, {D})(a, b)").replace("p(a, b)", "p(a, b, dummy)"),
    lambda: ((lambda a, b: (a, b, (a, b)))(f([1, 2, 3, 4]), f([5, 6, 7, 8])), {}),
    ["roundtrip"],
)
probe(
    "alias same point",
    f"p(a) {{ a @ {D} ← as_fieldop(λ(x) → ·x + 1.0, {D})(a); }}",
    lambda: ((f([1, 2, 3, 4]),), {}),
)
probe(
    "no-transform gtfn: extra domain dim (broadcast)",
    "p(a, out) { out @ c⟨ IDimₕ: [0, 2[, KDimᵥ: [0, 2[ ⟩ ← as_fieldop(λ(x) → ·x, c⟨ IDimₕ: [0, 2[, KDimᵥ: [0, 2[ ⟩)(a); }",
    lambda: ((f([1, 2]), fld([I, K], [0, 0], [[0, 0], [0, 0]], F)), {}),
)
probe(
    "domain dims reordered vs out",
    "p(a, out) { out @ c⟨ KDimᵥ: [0, 2[, IDimₕ: [0, 2[ ⟩ ← as_fieldop(λ(x) → ·x, c⟨ KDimᵥ: [0, 2[, IDimₕ: [0, 2[ ⟩)(a); }",
    lambda: ((f([1, 2]), fld([I, K], [0, 0], [[0, 0], [0, 0]], F)), {}),
)

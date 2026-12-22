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
D = "u⟨ Vertexₕ: [0, 3[ ⟩"


def m(tbl, skip=None, t=F):
    return lambda: ((fld([E], [0], [1, 2, 4], t), fld([V], [0], [0] * 3, t)), op(tbl, skip))


st = lambda e: f"p(a, out) {{ out @ {D} ← as_fieldop(λ(x) → {e}, {D})(a); }}"
R = "reduce(plus, 0.0)(neighbors(V2Eₒ, x))"
probe("reduce full", st(R), m(full))
probe("reduce skip", st(R), m(sk, -1))
probe("reduce nonzero init, skip", st("reduce(plus, 10.0)(neighbors(V2Eₒ, x))"), m(sk, -1))
probe(
    "reduce non-commutative lambda",
    st("reduce(λ(acc, y) → acc × 10.0 + y, 0.0)(neighbors(V2Eₒ, x))"),
    m(full),
)
probe(
    "reduce map const list",
    st("reduce(plus, 0.0)(map_list(multiplies)(neighbors(V2Eₒ, x), make_const_list(2.0)))"),
    m(sk, -1),
)
probe("shift neighbor", st("·⟪V2Eₒ, 1⟫(x)"), m(full))
probe("shift to skip", st("·⟪V2Eₒ, 1⟫(x)"), m(sk, -1))
probe("can_deref guard", st("if can_deref(⟪V2Eₒ, 1⟫(x)) then ·⟪V2Eₒ, 1⟫(x) else -1.0"), m(sk, -1))
probe("list_get", st("list_get(1, neighbors(V2Eₒ, x))"), m(full))
probe(
    "list_get on skip (compaction?)",
    st("list_get(0, neighbors(V2Eₒ, x))"),
    m([[-1, 1], [1, 2], [2, 0]], -1),
)
probe(
    "lift applied to a call (ill-formed: lift binds looser than call)",
    st("·⟪V2Eₒ, 0⟫(↑(λ(y) → ·y + 1.0)(x))"),
    m(full),
)
sp = lambda: (
    (fld([V, V2E], [0, 0], [[1, 2], [3, 4], [5, 6]], F), fld([V], [0], [0] * 3, F)),
    op(full),
)
probe("sparse field reduce only", st("reduce(plus, 0.0)(·x)"), sp)
probe(
    "sparse field with neighbors",
    f"p(s, a, out) {{ out @ {D} ← as_fieldop(λ(y, x) → reduce(λ(c, u, v) → c + u × v, 0.0)(·y, neighbors(V2Eₒ, x)), {D})(s, a); }}",
    lambda: (
        (
            fld([V, V2E], [0, 0], [[1, 2], [3, 4], [5, 6]], F),
            fld([E], [0], [1, 2, 4], F),
            fld([V], [0], [0] * 3, F),
        ),
        op(full),
    ),
)

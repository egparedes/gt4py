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
f = lambda v, t=F, s=0, d=K: fld([d], [s], v, t)
D = "c⟨ KDimᵥ: [0, 4[ ⟩"
DI = "c⟨ IDimₕ: [0, 4[ ⟩"
sc = lambda fwd, init="0.0", body="c + ·x", dm=D: (
    f"p(a, out) {{ out @ {dm} ← as_fieldop(scan(λ(c, x) → {body}, {fwd}, {init}, KDimᵥ), {dm})(a); }}"
)
a = lambda: ((f([1, 2, 3, 4]), f([0] * 4)), {})
probe("scan fwd", sc("True"), a)
probe("scan bwd", sc("False"), a)
probe("scan partial domain", sc("True", dm="c⟨ KDimᵥ: [1, 3[ ⟩"), a)
probe(
    "scan init is param",
    "p(s, a, out) { out @ %s ← as_fieldop(scan(λ(c, x) → c + ·x, True, s, KDimᵥ), %s)(a); }"
    % (D, D),
    lambda: ((np.float64(10), f([1, 2, 3, 4]), f([0] * 4)), {}),
)
probe(
    "scan arg shifted in K",
    "p(a, out) { out @ %s ← as_fieldop(scan(λ(c, x) → c + ·⟪KDimᵥ→KDimᵥ, 1⟫(x), True, 0.0, KDimᵥ), %s)(a); }"
    % (D, D),
    lambda: ((f([1, 2, 3, 4, 5]), f([0] * 4)), {}),
)
probe("scan int init float body", sc("True", "0"), a)
g = lambda t, v: lambda: ((f(v, t, 0, I), f([0] * 4, "bool" if t == "b" else t, 0, I)), {})
un = lambda e: f"p(a, out) {{ out @ {DI} ← as_fieldop(λ(x) → {e}, {DI})(a); }}"
probe(
    "cast f64->i32",
    un("cast_(·x, int32)"),
    lambda: ((f([1.7, -1.7, 2.5, -2.5], F, 0, I), f([0] * 4, "int32", 0, I)), {}),
)
probe("neg i32", un("neg(·x)"), g("int32", [1, -2, 3, 0]))
probe("abs int min", un("abs(·x)"), g("int32", [-(2**31), -1, 0, 1]))
probe("trunc/floor f64", un("floor(·x) + trunc(·x)"), g(F, [1.5, -1.5, 0.2, -0.2]))
probe("power f64,i32", un("power(·x, 2)"), g(F, [1.5, -1.5, 0.2, -0.2]))
probe(
    "int division by zero, not selected",
    un("if ·x == 0 then 0 else 10 / ·x"),
    g("int32", [0, 1, 2, 5]),
)
probe(
    "and_ short circuit",
    "p(a, out) { out @ %s ← as_fieldop(λ(x) → if (·x > 0 ∧ 10 / ·x > 4) then 1 else 0, %s)(a); }"
    % (DI, DI),
    g("int32", [0, 1, 2, 5]),
)
probe("let shadowing builtin name", un("(λ(plus) → plus)(·x)"), g(F, [1, 2, 3, 4]))
probe(
    "concat_where",
    "p(a, b, out) { out @ %s ← concat_where(IDimₕ < 2, a, b); }" % DI,
    lambda: ((f([1, 2, 3, 4], F, 0, I), f([5, 6, 7, 8], F, 0, I), f([0] * 4, F, 0, I)), {}),
)
probe(
    "concat_where partial fields",
    "p(a, b, out) { out @ %s ← concat_where(IDimₕ < 2, a, b); }" % DI,
    lambda: ((f([1, 2], F, 0, I), f([7, 8], F, 2, I), f([0] * 4, F, 0, I)), {}),
)
probe(
    "get_domain_range",
    "p(a, out) { out @ c⟨ IDimₕ: [get_domain_range(out, IDimₕ)[0], get_domain_range(out, IDimₕ)[1][ ⟩ ← as_fieldop(λ(x) → ·x)(a); }",
    lambda: ((f([1, 2, 3, 4], F, 0, I), f([0] * 4, F, 0, I)), {}),
)

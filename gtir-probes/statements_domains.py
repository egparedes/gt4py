# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# ruff: noqa
from harness import *

D = "c⟨ IDimₕ: [0, 4[ ⟩"
F = "float64"
Z = [0] * 4
f = lambda v, t=F, s=0: fld([I], [s], v, t)
off = "IDimₕ→IDimₕ"
# aliasing: read and write the same field with a shift
probe(
    "alias shifted self-assign",
    f"p(a) {{ a @ {D} ← as_fieldop(λ(x) → ·⟪{off}, -1⟫(x), {D})(a); }}",
    lambda: ((f([9, 1, 2, 3, 4], F, -1),), {}),
)
probe(
    "sequential statements",
    f"p(a, b) {{ b @ {D} ← as_fieldop(λ(x) → ·x + 1.0, {D})(a); b @ {D} ← as_fieldop(λ(x) → ·x × 2.0, {D})(b); }}",
    lambda: ((f([1, 2, 3, 4]), f(Z)), {}),
)
probe(
    "tuple swap a,b <- b,a (prints b)",
    f"p(a, b) {{ {{a, b}} @ {D} ← as_fieldop(λ(x, y) → {{·y, ·x}}, {D})(a, b); }}",
    lambda: ((f([1, 2, 3, 4]), f([5, 6, 7, 8])), {}),
)
probe(
    "tuple swap a,b <- b,a (prints a)",
    f"p(b, a) {{ {{a, b}} @ {D} ← as_fieldop(λ(x, y) → {{·y, ·x}}, {D})(a, b); }}",
    lambda: ((f([5, 6, 7, 8]), f([1, 2, 3, 4])), {}),
)
probe(
    "out of bounds read",
    f"p(a, out) {{ out @ {D} ← as_fieldop(λ(x) → ·⟪{off}, 1⟫(x), {D})(a); }}",
    lambda: ((f([1, 2, 3, 4]), f(Z)), {}),
)
probe(
    "guarded out of bounds via if_ on index",
    f"p(a, out) {{ out @ {D} ← as_fieldop(λ(x, i) → if ·i < 3:i32 then ·⟪{off}, 1⟫(x) else 0.0, {D})(a, index(IDimₕ)); }}",
    lambda: ((f([1, 2, 3, 4]), f(Z)), {}),
)
probe(
    "domain smaller than out",
    "p(a, out) { out @ c⟨ IDimₕ: [1, 3[ ⟩ ← as_fieldop(λ(x) → ·x, c⟨ IDimₕ: [1, 3[ ⟩)(a); }",
    lambda: ((f([1, 2, 3, 4]), f([-1] * 4)), {}),
)
probe(
    "empty domain",
    "p(a, out) { out @ c⟨ IDimₕ: [2, 2[ ⟩ ← as_fieldop(λ(x) → ·x, c⟨ IDimₕ: [2, 2[ ⟩)(a); }",
    lambda: ((f([1, 2, 3, 4]), f([-1] * 4)), {}),
)
probe(
    "negative-extent domain",
    "p(a, out) { out @ c⟨ IDimₕ: [3, 1[ ⟩ ← as_fieldop(λ(x) → ·x, c⟨ IDimₕ: [3, 1[ ⟩)(a); }",
    lambda: ((f([1, 2, 3, 4]), f([-1] * 4)), {}),
)
probe(
    "inner domain smaller than set_at",
    f"p(a, out) {{ out @ {D} ← as_fieldop(λ(x) → ·x, c⟨ IDimₕ: [1, 3[ ⟩)(a); }}",
    lambda: ((f([1, 2, 3, 4]), f([-1] * 4)), {}),
)
probe(
    "no inner domain",
    f"p(a, out) {{ out @ {D} ← as_fieldop(λ(x) → ·x)(a); }}",
    lambda: ((f([1, 2, 3, 4]), f(Z)), {}),
)
probe(
    "target is wider tuple prefix (expr longer)",
    f"p(a, out) {{ {{out}} @ {D} ← as_fieldop(λ(x) → {{·x, ·x + 1.0}}, {D})(a); }}",
    lambda: ((f([1, 2, 3, 4]), f(Z)), {}),
)
probe(
    "scalar argument to as_fieldop",
    f"p(s, out) {{ out @ {D} ← as_fieldop(λ(x) → ·x, {D})(s); }}",
    lambda: ((np.float64(3.0), f(Z)), {}),
)
probe("direct field copy", f"p(a, out) {{ out @ {D} ← a; }}", lambda: ((f([1, 2, 3, 4]), f(Z)), {}))
probe(
    "if stmt",
    f"p(c, a, out) {{ if (c) {{ out @ {D} ← as_fieldop(λ(x) → ·x, {D})(a); }} else {{ }} }}",
    lambda: ((np.bool_(False), f([1, 2, 3, 4]), f([-1] * 4)), {}),
)

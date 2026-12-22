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


def bin_(op, a, b, t, to=None):
    to = to or t
    probe(
        f"{op} {t}",
        f"p(a, b, out) {{ out @ {D} ← as_fieldop(λ(x, y) → {op}(·x, ·y), {D})(a, b); }}",
        lambda: ((fld([I], [0], a, t), fld([I], [0], b, t), fld([I], [0], [0] * 4, to)), {}),
    )


probe(
    "copy",
    f"p(a, out) {{ out @ {D} ← as_fieldop(λ(x) → ·x, {D})(a); }}",
    lambda: ((fld([I], [0], [1, 2, 3, 4], "float64"), fld([I], [0], [0] * 4, "float64")), {}),
)
bin_("divides", [-7, 7, -7, 7], [2, 2, -2, -2], "int32")
bin_("floordiv", [-7, 7, -7, 7], [2, 2, -2, -2], "int32")
bin_("mod", [-7, 7, -7, 7], [2, 2, -2, -2], "int32")
bin_("mod", [-7, 7, -7, 7], [2, 2, -2, -2], "float64")
bin_("fmod", [-7, 7, -7, 7], [2, 2, -2, -2], "float64")
bin_("maximum", [float("nan"), 1, 1, 2], [1, float("nan"), 2, 1], "float64")
bin_("minimum", [float("nan"), 1, 1, 2], [1, float("nan"), 2, 1], "float64")
bin_("power", [2, -2, 3, 2], [3, 3, 2, 0], "int32")
bin_("xor_", [1, 1, 0, 0], [1, 0, 1, 0], "bool")
bin_("plus", [2147483647, 1, 1, 1], [1, 1, 1, 1], "int32")
bin_("not_eq", [1, 2, 3, 4], [1, 0, 3, 0], "int32", "bool")
# the intermediate value of an integer division, not only its value after the write
probe(
    "(divides) x y then multiplies y, int32",
    f"p(a, b, out) {{ out @ {D} ← as_fieldop(λ(x, y) → ·x / ·y × ·y, {D})(a, b); }}",
    lambda: (
        (
            fld([I], [0], [-7, 7, -7, 7], "int32"),
            fld([I], [0], [2, 2, -2, -2], "int32"),
            fld([I], [0], [0] * 4, "int32"),
        ),
        {},
    ),
)

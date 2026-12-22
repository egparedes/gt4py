# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# ruff: noqa
from harness import *

DI = "c⟨ IDimₕ: [0, 4[ ⟩"
f = lambda v, t="int32", s=0: fld([I], [s], v, t)
probe(
    "and_ guards int division",
    "p(a, out) { out @ %s ← as_fieldop(λ(x) → if (·x > 0 ∧ 10 / ·x > 4) then 1 else 0, %s)(a); }"
    % (DI, DI),
    lambda: ((f([0, 1, 2, 5]), f([0] * 4)), {}),
    ["roundtrip", "gtfn", "dace", "dace_noopt"],
)
probe(
    "and_ no zero",
    "p(a, out) { out @ %s ← as_fieldop(λ(x) → if (·x > 0 ∧ 10 / ·x > 4) then 1 else 0, %s)(a); }"
    % (DI, DI),
    lambda: ((f([4, 1, 2, 5]), f([0] * 4)), {}),
    ["dace", "dace_noopt"],
)

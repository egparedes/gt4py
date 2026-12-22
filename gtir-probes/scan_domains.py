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
f = lambda v, s=0: fld([K], [s], v, F)
d = lambda a, b: f"c⟨ KDimᵥ: [{a}, {b}[ ⟩"
sc = "(as_fieldop(scan(λ(c, x) → c + ·x, True, 0.0, KDimᵥ){dom})(a))"
sh = "·⟪KDimᵥ→KDimᵥ, 1⟫(s)"
A = lambda: ((f([1, 2, 3, 4]), f([0] * 4)), {})
W = ["roundtrip", "rt_notransf", "gtir", "gtfn", "gtfn_notransf", "dace", "dace_noopt"]
probe(
    "domainless scan, consumer shifted by +1",
    f"p(a, out) {{ out @ {d(0, 3)} ← as_fieldop(λ(s) → {sh})({sc.format(dom='')}); }}",
    A,
    W,
)
probe(
    "scan with explicit [0,4[, consumer shifted by +1",
    f"p(a, out) {{ out @ {d(0, 3)} ← as_fieldop(λ(s) → {sh}, {d(0, 3)})({sc.format(dom=', ' + d(0, 4))}); }}",
    A,
    W,
)
probe(
    "let-shared domainless scan, used at 0 and +1",
    f"p(a, out) {{ out @ {d(0, 3)} ← (λ(q) → as_fieldop(λ(s) → ·s × 100.0 + {sh})(q))({sc.format(dom='')}); }}",
    A,
    W,
)
probe(
    "domainless scan, target starts at 2",
    f"p(a, out) {{ out @ {d(2, 4)} ← {sc.format(dom='')}; }}",
    A,
    W,
)
probe(
    "scan explicit [0,4[, target starts at 2",
    f"p(a, out) {{ out @ {d(2, 4)} ← {sc.format(dom=', ' + d(0, 4))}; }}",
    A,
    W,
)

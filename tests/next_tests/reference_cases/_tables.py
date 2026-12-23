# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""The dtypes and the generated blocks that only the GT4Py Next language reference has.

`_suite` imports this module in an environment without `gt4py`, so it can only use the
standard library.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any, Final

from next_tests.reference_suite import Suite, render_table


# -- Dtypes ------------------------------------------------------------------------

KINDS: Final = {
    "bool": "bool",
    **{f"int{w}": "int" for w in (8, 16, 32, 64)},
    **{f"uint{w}": "uint" for w in (8, 16, 32, 64)},
    **{f"float{w}": "float" for w in (32, 64)},
}
BITS: Final = {dt: (1 if dt == "bool" else int(re.sub(r"\D", "", dt))) for dt in KINDS}


def literal_dtype_at_main(literal: str) -> str:
    if literal in ("True", "False"):
        return "bool"
    if "." in literal:
        return "float64"
    return "int32" if -(2**31) <= int(literal) < 2**31 else "int64"


def literal_fits(tables: Mapping[str, Any], literal: str, dtype: str) -> bool:
    """Whether a literal can take `dtype` from its context (rules `lit-*`)."""
    kind = KINDS[dtype]
    if literal in ("True", "False"):
        return kind == "bool"
    if "." in literal:
        return kind == "float"
    n = int(literal)
    if kind == "float":
        return abs(n) <= tables["meta"]["float_exact_bound"][dtype]
    if kind == "int":
        return -(2 ** (BITS[dtype] - 1)) <= n < 2 ** (BITS[dtype] - 1)
    if kind == "uint":
        return 0 <= n < 2 ** BITS[dtype]
    return False


# -- Generated blocks of the pages ------------------------------------------------


def _kinds_text(kinds: list[str]) -> str:
    names = {
        "bool": "`bool`",
        "int": "signed integer",
        "uint": "unsigned integer",
        "float": "floating-point",
    }
    return ", ".join(names[k] for k in kinds) if kinds else "none"


def _render_dtypes(tables: Mapping[str, Any]) -> str:
    aliases = {"bool": "`bool`", "int64": "`int`", "float64": "`float`"}
    rows = [
        [
            f"`{dt}`",
            _kinds_text([KINDS[dt]]),
            str(BITS[dt]) if dt != "bool" else "",
            aliases.get(dt, ""),
        ]
        for dt in tables["meta"]["dtypes"]
    ]
    return render_table(["Dtype", "Kind", "Bits", "Python annotation"], rows)


def _render_literals(tables: Mapping[str, Any]) -> str:
    dtypes = tables["meta"]["dtypes"]
    literals = [*tables["meta"]["int_literals"], *tables["meta"]["other_literals"]]
    rows = [
        [
            f"`{lit}`",
            f"`{literal_dtype_at_main(lit)}`",
            ", ".join(f"`{dt}`" for dt in dtypes if literal_fits(tables, lit, dt)),
        ]
        for lit in literals
    ]
    return render_table(["Literal", "Dtype at `main`", "Dtypes it can take (reference)"], rows)


def render_blocks(suite: Suite) -> dict[str, str]:
    """The generated blocks that only this suite has, by block name."""
    tables = suite.tables
    return {
        "dtypes": _render_dtypes(tables),
        "literals": _render_literals(tables),
    }

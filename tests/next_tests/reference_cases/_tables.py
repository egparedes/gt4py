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


def render_blocks(suite: Suite) -> dict[str, str]:
    """The generated blocks that only this suite has, by block name."""
    tables = suite.tables
    return {
        "dtypes": _render_dtypes(tables),
    }

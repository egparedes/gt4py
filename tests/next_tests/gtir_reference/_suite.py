# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Description of the conformance suite of GTIR, and the generated blocks of its pages."""

from __future__ import annotations

import pathlib
from typing import Final

from next_tests import reference_suite as core


_HERE: Final = pathlib.Path(__file__).resolve().parent


def _render_operators(tables: core.Tables) -> str:
    rows = []
    for op in sorted(tables["operator"], key=lambda op: op["precedence"]):
        binary = op["arity"] == 2
        form = f"a {op['symbol']} b" if binary else f"{op['symbol']}a"
        call = f"{op['builtin']}(a, b)" if binary else f"{op['builtin']}(a)"
        rows.append([str(op["precedence"]), f"`{form}`", f"`{call}`"])
    return core.render_table(["Precedence", "Form", "Call"], rows)


def _render_scalars(tables: core.Tables) -> str:
    rows = [[f"`{scalar['name']}`", f"`{scalar['suffix']}`"] for scalar in tables["scalar"]]
    return core.render_table(["Type builtin", "Name in the text form"], rows)


def _render_builtins(suite: core.Suite) -> str:
    rows = [
        [", ".join(f"`{name}`" for name in entry["names"]), core.rule_link(suite, entry["rule"])]
        for entry in suite.tables["builtin"]
    ]
    return core.render_table(["Builtins", "Typing rule"], rows)


SUITE: Final = core.Suite(
    name="gtir",
    cases_dir=_HERE,
    pages_dir=core.REPO_ROOT / "docs" / "development" / "next" / "gtir",
    chapters=("syntax", "types"),
    case_glob="*/*.gtir",
    # - `same`: another text for the same program, the calls that a short form stands for.
    # - `params`, `offsets`: the types of the parameters and connectivities, see `notation`.
    # - `type`: the type of the expression, in a case that is not a whole program.
    header_keys=("same", "params", "offsets", "type"),
    implementations=("parser", "printer", "inference"),
    links="github",
    extra_blocks=lambda suite: {
        "operators": _render_operators(suite.tables),
        "scalars": _render_scalars(suite.tables),
        "builtins": _render_builtins(suite),
    },
)

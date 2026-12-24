# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Build the program of a case of the GTIR suite."""

from __future__ import annotations

from gt4py.next.iterator import ir, pretty_printer
from gt4py.next.iterator.pretty_parser import pparse
from gt4py.next.type_system import type_info, type_specifications as ts

from next_tests import reference_suite as core

from . import notation, type_checker


def _wrap(source: str, params: dict[str, ts.DataType], type_text: str, unstructured: bool) -> str:
    """The text of a program that assigns an expression of the given type to `out`."""
    type_ = notation.parse_type(type_text)
    fields = [t for t in type_info.primitive_constituents(type_) if isinstance(t, ts.FieldType)]
    if fields:
        dims = "".join(
            f"{', ' if i else ''}{dim.value}{pretty_printer.AXIS_KIND_SUFFIX[dim.kind]}: [0, 4["
            for i, dim in enumerate(fields[0].dims)
        )
        domain = f"{'u' if unstructured else 'c'}⟨ {dims} ⟩"
        params["out"] = type_
        expr = source
    else:
        # A scalar expression becomes the body of a stencil without arguments.
        domain = "c⟨ IDimₕ: [0, 4[ ⟩"
        params["out"] = type_info.tree_map_type(
            lambda t: ts.FieldType(dims=[notation.dimension("IDimₕ")], dtype=t)
        )(type_)
        expr = f"as_fieldop(λ() → {source}, {domain})()"
    return f"case({', '.join(params)}) {{ out @ {domain} ← {expr}; }}"


def load_program(case: core.Case) -> tuple[ir.Program, type_checker.Offsets]:
    """The program of a case, with the types of its parameters, and the types of its offsets.

    A case with a `type` in its header is an expression, which is made into a program.
    """
    params = notation.parse_params(case.extra.get("params", ""))
    offsets = notation.parse_offsets(case.extra.get("offsets", ""))
    source = case.source
    if "type" in case.extra:
        source = _wrap(source, params, case.extra["type"], bool(offsets))
    program = pparse(source)
    assert isinstance(program, ir.Program)
    if undeclared := {param.id for param in program.params} ^ params.keys():
        raise ValueError(f"Case '{case.id}': no type or no parameter for {sorted(undeclared)}.")
    for param in program.params:
        param.type = params[param.id]
    return program, offsets

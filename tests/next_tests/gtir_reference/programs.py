# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Build the program of a case of the GTIR suite."""

from __future__ import annotations

import dataclasses
from collections.abc import Mapping, Sequence

import numpy as np

from gt4py.next.iterator import ir, pretty_printer
from gt4py.next.iterator.pretty_parser import pparse
from gt4py.next.type_system import type_info, type_specifications as ts

from next_tests import reference_suite as core

from . import data, notation, type_checker


def _wrap(
    source: str,
    params: dict[str, ts.DataType],
    type_text: str,
    unstructured: bool,
    ranges: Sequence[tuple[int, int]] | None = None,
) -> str:
    """The text of a program that assigns an expression of the given type to `out`.

    `ranges` are the ranges of the domain, `[0, 4[` for all dimensions by default.
    """
    type_ = notation.parse_type(type_text)
    fields = [t for t in type_info.primitive_constituents(type_) if isinstance(t, ts.FieldType)]
    if fields:
        dims = "".join(
            f"{', ' if i else ''}{dim.value}{pretty_printer.AXIS_KIND_SUFFIX[dim.kind]}: "
            f"[{start}, {stop}["
            for i, (dim, (start, stop)) in enumerate(
                zip(fields[0].dims, ranges or [(0, 4)] * len(fields[0].dims), strict=True)
            )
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

    def domains(type_: ts.DataType) -> str:
        # One domain for each element of a tuple, as the frontend writes it.
        if isinstance(type_, ts.TupleType):
            return f"{{{', '.join(map(domains, type_.types))}}}"
        return domain

    return f"case({', '.join(params)}) {{ out @ {domains(params['out'])} ← {expr}; }}"


def _ranges(case: core.Case) -> list[tuple[int, int]] | None:
    """The domain of the data that a case has for the result of its expression."""
    type_ = notation.parse_type(case.extra["type"])
    types = {"out": type_, **notation.parse_params(case.extra.get("params", ""))}
    # If the result is undefined, `out` is an input.
    values = data.parse_data(case.extra.get("output", case.extra.get("input", "")), types)
    if "out" not in values:
        return None
    result = values["out"]
    while isinstance(result, tuple):
        result = result[0]
    if not isinstance(result, data.FieldData):
        raise ValueError(f"Case '{case.id}': a result has to be a field.")
    return [
        (start, start + size) for start, size in zip(result.start, result.values.shape, strict=True)
    ]


def load_program(case: core.Case) -> tuple[ir.Program, type_checker.Offsets]:
    """The program of a case, with the types of its parameters, and the types of its offsets.

    A case with a `type` in its header is an expression, which is made into a program.
    """
    params = notation.parse_params(case.extra.get("params", ""))
    offsets = notation.parse_offsets(case.extra.get("offsets", ""))
    source = case.source
    if "type" in case.extra:
        source = _wrap(source, params, case.extra["type"], bool(offsets), _ranges(case))
    program = pparse(source)
    assert isinstance(program, ir.Program)
    if undeclared := {param.id for param in program.params} ^ params.keys():
        raise ValueError(f"Case '{case.id}': no type or no parameter for {sorted(undeclared)}.")
    for param in program.params:
        param.type = params[param.id]
    return program, offsets


@dataclasses.dataclass(frozen=True)
class Execution:
    """A program with the data to run it on.

    Attributes:
        program: The program, with the types of its parameters.
        offsets: The types of the connectivities.
        tables: The neighbor table of each connectivity.
        inputs: The arguments by name. The initial elements of the other parameters have
            no meaning: the program must not read them, and must assign all of them.
        outputs: The expected values of the parameters that the program changes.
        tolerance: The accepted relative error of floating-point results.
        shared: Parameters that have the same memory as another one, with its name.
            They are not in `inputs` or `outputs`.
    """

    program: ir.Program
    offsets: type_checker.Offsets
    tables: Mapping[str, np.ndarray]
    inputs: Mapping[str, data.Data]
    outputs: Mapping[str, data.Data]
    tolerance: float
    shared: Mapping[str, str]


class WrongResult(Exception):
    """An implementation computes another result than a case expects."""


def load_execution(case: core.Case) -> Execution:
    """The program and the data of a case on what a program computes."""
    program, offsets = load_program(case)
    types = {str(param.id): param.type for param in program.params}
    inputs = data.parse_data(case.extra.get("input", ""), types)
    outputs = data.parse_data(case.extra.get("output", ""), types)
    pairs = filter(None, case.extra.get("shared", "").split(","))
    shared = {name.strip(): other.strip() for name, other in (pair.split("=") for pair in pairs)}
    if not shared.items() <= {(a, b) for a in types for b in inputs.keys() - shared.keys()}:
        raise ValueError(f"Case '{case.id}': 'shared' names no parameter with data.")
    if missing := types.keys() - inputs.keys() - outputs.keys() - shared.keys():
        raise ValueError(f"Case '{case.id}': no data for {sorted(missing)}.")
    return Execution(
        program,
        offsets,
        data.parse_tables(case.extra.get("tables", ""), offsets),
        inputs,
        outputs,
        float(case.extra.get("tolerance", 0.0)),
        shared,
    )


def check_results(execution: Execution, results: Mapping[str, data.Data]) -> None:
    """Compare the values of all parameters after a run with the expected ones.

    Raises:
        WrongResult: If an output is wrong, or if another parameter was changed.
    """
    for name, expected in {**execution.inputs, **execution.outputs}.items():
        tolerance = execution.tolerance if name in execution.outputs else 0.0
        if problem := data.mismatch(results[name], expected, tolerance):
            raise WrongResult(f"{name}: {problem}.")

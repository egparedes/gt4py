# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause
"""Run the cases of the GTIR suite on the backends of `gt4py.next`."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

import numpy as np

import gt4py.next as gtx
from gt4py.next import backend as next_backend, common
from gt4py.next.otf import arguments

from next_tests import definitions

from . import data, programs


#: The backend of each implementation that runs programs.
BACKENDS: Final = {
    "roundtrip": definitions.ProgramBackendId.ROUNDTRIP,
    "gtir": definitions.ProgramBackendId.GTIR_EMBEDDED,
    "gtfn": definitions.ProgramBackendId.GTFN_CPU,
    "dace": definitions.OptionalProgramBackendId.DACE_CPU,
}


class OutsideWrite(Exception):
    """A backend wrote to memory around a field."""


#: Number of guard elements on each side of a field.
_GUARD: Final = 4


class _Memory:
    """The memory of the arguments, with guard elements that a backend must not write."""

    def __init__(self, backend: next_backend.Backend) -> None:
        self.backend = backend
        self.fields: list[tuple[gtx.Field, np.ndarray]] = []

    def argument(self, value: data.Data) -> Any:
        if isinstance(value, tuple):
            return tuple(map(self.argument, value))
        if not isinstance(value, data.FieldData):
            return value
        inner, outer, padding = {}, {}, []
        for dim, start, size in zip(value.dims, value.start, value.values.shape, strict=True):
            guard = 0 if dim.kind == common.DimensionKind.LOCAL else _GUARD
            inner[dim] = (start, start + size)
            outer[dim] = (start - guard, start + size + guard)
            padding.append((guard, guard))
        values = np.pad(value.values, padding, constant_values=_fill(value.values.dtype))
        field = gtx.as_field(gtx.domain(outer), values, allocator=self.backend)
        self.fields.append(
            (field, np.pad(np.zeros(value.values.shape), padding, constant_values=1))
        )
        return field[gtx.domain(inner)] if inner else field

    def check(self) -> None:
        for field, is_guard in self.fields:
            values = np.asarray(field.asnumpy())
            if not np.all(values[is_guard == 1] == _fill(values.dtype)):
                raise OutsideWrite(f"An assignment writes outside of a field on {field.domain}.")


def _connectivity(
    type_: common.NeighborConnectivityType, table: np.ndarray, backend: next_backend.Backend
) -> common.NeighborConnectivity:
    """A connectivity with valid rows around the table.

    A program with a defect can read them, and must not follow an arbitrary index.
    """
    source, local = type_.domain
    size, neighbors = table.shape
    connectivity = gtx.as_connectivity(
        gtx.domain({source: (-_GUARD, size + _GUARD), local: (0, neighbors)}),
        type_.codomain,
        np.pad(table, ((_GUARD, _GUARD), (0, 0)), constant_values=0),
        skip_value=data.NO_NEIGHBOR if data.NO_NEIGHBOR in table else None,
        allocator=backend,
    )
    return connectivity[gtx.domain({source: (0, size), local: (0, neighbors)})]


def _fill(dtype: np.dtype) -> Any:
    """A value that is easy to recognize."""
    if dtype.kind == "b":
        return True
    return (np.finfo if dtype.kind == "f" else np.iinfo)(dtype).max


def _garbage(value: data.Data) -> data.Data:
    """Data on the same domain with elements that are easy to recognize in a result."""
    if isinstance(value, tuple):
        return tuple(map(_garbage, value))
    assert isinstance(value, data.FieldData)
    values = np.full_like(value.values, _fill(value.values.dtype))
    return data.FieldData(value.dims, value.start, values)


def _result(argument: Any, like: data.Data) -> data.Data:
    if isinstance(like, tuple):
        return tuple(_result(a, x) for a, x in zip(argument, like, strict=True))
    if not isinstance(like, data.FieldData):
        return argument
    return data.FieldData(like.dims, like.start, np.asarray(argument.asnumpy()))


def run(implementation: str, execution: programs.Execution) -> dict[str, data.Data]:
    """Compile and run a program; gives the values of all parameters after the run.

    Raises:
        OutsideWrite: If the program changed memory next to one of the fields.
    """
    backend = BACKENDS[implementation].load()
    assert isinstance(backend, next_backend.Backend)
    initial: Mapping[str, data.Data] = {
        **{name: _garbage(value) for name, value in execution.outputs.items()},
        **execution.inputs,
    }
    offset_provider = {
        name: _connectivity(execution.offsets[name], table, backend)
        for name, table in execution.tables.items()
    }
    names = [str(param.id) for param in execution.program.params]
    memory = _Memory(backend)
    arguments_ = {name: memory.argument(value) for name, value in initial.items()}
    args = [arguments_[execution.shared.get(name, name)] for name in names]
    compiled = backend.compile(
        execution.program,
        arguments.CompileTimeArgs.from_concrete(*args, offset_provider=offset_provider),
    )
    compiled(*args, offset_provider=offset_provider)
    memory.check()
    return {
        name: _result(arg, initial[name])
        for name, arg in zip(names, args, strict=True)
        if name in initial
    }

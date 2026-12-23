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
from gt4py.next import backend as next_backend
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


def _argument(value: data.Data, backend: next_backend.Backend) -> Any:
    if isinstance(value, tuple):
        return tuple(_argument(v, backend) for v in value)
    if not isinstance(value, data.FieldData):
        return value
    domain = {
        dim: (start, start + size)
        for dim, start, size in zip(value.dims, value.start, value.values.shape, strict=True)
    }
    return gtx.as_field(gtx.domain(domain), value.values.copy(), allocator=backend)


def _garbage(value: data.Data) -> data.Data:
    """Data on the same domain with elements that are easy to recognize in a result."""
    if isinstance(value, tuple):
        return tuple(map(_garbage, value))
    assert isinstance(value, data.FieldData)
    dtype = value.values.dtype
    info = {"f": np.finfo, "b": lambda _: None}.get(dtype.kind, np.iinfo)(dtype)
    fill = info.max if info else True
    return data.FieldData(value.dims, value.start, np.full_like(value.values, fill))


def _result(argument: Any, like: data.Data) -> data.Data:
    if isinstance(like, tuple):
        return tuple(_result(a, x) for a, x in zip(argument, like, strict=True))
    if not isinstance(like, data.FieldData):
        return argument
    return data.FieldData(like.dims, like.start, np.asarray(argument.asnumpy()))


def run(implementation: str, execution: programs.Execution) -> dict[str, data.Data]:
    """Compile and run a program; gives the values of all parameters after the run."""
    backend = BACKENDS[implementation].load()
    assert isinstance(backend, next_backend.Backend)
    initial: Mapping[str, data.Data] = {
        **{name: _garbage(value) for name, value in execution.outputs.items()},
        **execution.inputs,
    }
    offset_provider = {}
    for name, table in execution.tables.items():
        type_ = execution.offsets[name]
        offset_provider[name] = gtx.as_connectivity(
            [*type_.domain],
            type_.codomain,
            table,
            skip_value=data.NO_NEIGHBOR if data.NO_NEIGHBOR in table else None,
            allocator=backend,
        )
    names = [str(param.id) for param in execution.program.params]
    arguments_ = {name: _argument(value, backend) for name, value in initial.items()}
    args = [arguments_[execution.shared.get(name, name)] for name in names]
    compiled = backend.compile(
        execution.program,
        arguments.CompileTimeArgs.from_concrete(*args, offset_provider=offset_provider),
    )
    compiled(*args, offset_provider=offset_provider)
    return {
        name: _result(arg, initial[name])
        for name, arg in zip(names, args, strict=True)
        if name in initial
    }

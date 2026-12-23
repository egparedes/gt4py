# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause
"""Text notation of the data that a case of the GTIR suite runs on, and of its results.

The header of the case gives values by name, in the syntax of TOML:

    # input: a = [1.0, 2.0, 3.0], b = {start = [2], values = [4.0, 5.0]}, n = 3
    # tables: V2E = [[0, 1], [1, 2], [2, -1]]
    # output: out = [1.0, 2.0, 3.0]

The values of a field are nested lists. The indices of all its dimensions start at 0,
unless `start` gives others. In a table of neighbors, -1 stands for a missing neighbor.
"""

from __future__ import annotations

import dataclasses
import tomllib
from collections.abc import Mapping
from typing import Any, Final

import numpy as np

from gt4py.next import common
from gt4py.next.type_system import type_specifications as ts


#: What a table has instead of a neighbor that does not exist.
NO_NEIGHBOR: Final = -1


@dataclasses.dataclass(frozen=True)
class FieldData:
    """The elements of a field on a product of ranges.

    Attributes:
        dims: The dimensions of the field.
        start: The first index of each dimension.
        values: The elements, as an array of the element type.
    """

    dims: tuple[common.Dimension, ...]
    start: tuple[int, ...]
    values: np.ndarray


#: A scalar, a field, or a tuple of data.
Data = np.generic | FieldData | tuple["Data", ...]


def dtype_of(type_: ts.ScalarType) -> np.dtype:
    return np.dtype(type_.kind.name.lower())


def _array(value: Any, dtype: np.dtype, ndim: int) -> np.ndarray:
    # Without `dtype`, so that NumPy does not convert a value that does not fit.
    raw = np.asarray(value)
    if raw.ndim != ndim:
        raise ValueError(f"{value} does not have {ndim} dimensions.")
    if raw.size and (raw.dtype.kind == "b") != (dtype.kind == "b"):
        raise ValueError(f"{value} are not values of type '{dtype}'.")
    if raw.size and dtype.kind in "iu":
        info = np.iinfo(dtype)
        if raw.dtype.kind not in "iu" or raw.min() < info.min or raw.max() > info.max:
            raise ValueError(f"{value} are not values of type '{dtype}'.")
    return raw.astype(dtype)


def _data(value: Any, type_: ts.DataType) -> Data:
    match type_:
        case ts.TupleType():
            return tuple(_data(v, t) for v, t in zip(value, type_.types, strict=True))
        case ts.FieldType():
            assert isinstance(type_.dtype, ts.ScalarType)
            start = [0] * len(type_.dims)
            if isinstance(value, dict):
                start, value = value["start"], value["values"]
            array = _array(value, dtype_of(type_.dtype), len(type_.dims))
            if len(start) != len(type_.dims):
                raise ValueError(f"'start' needs {len(type_.dims)} indices, not {start}.")
            return FieldData(tuple(type_.dims), tuple(start), array)
        case ts.ScalarType():
            return _array(value, dtype_of(type_), 0)[()]
    raise ValueError(f"No notation for data of type '{type_}'.")


def _parse(text: str) -> dict[str, Any]:
    return tomllib.loads(f"data = {{{text}}}")["data"]


def parse_data(text: str, types: Mapping[str, ts.DataType]) -> dict[str, Data]:
    """The data by name for a notation such as `a = [1.0, 2.0], n = 3`."""
    values = _parse(text)
    if unknown := values.keys() - types.keys():
        raise ValueError(f"Data for unknown parameters {sorted(unknown)}.")
    return {name: _data(value, types[name]) for name, value in values.items()}


def parse_tables(
    text: str, offsets: Mapping[str, common.NeighborConnectivityType]
) -> dict[str, np.ndarray]:
    """The neighbor tables by offset for a notation such as `V2E = [[0, 1], [1, -1]]`."""
    tables = {name: _array(value, np.dtype("int32"), 2) for name, value in _parse(text).items()}
    if tables.keys() != offsets.keys():
        raise ValueError(f"Tables for {sorted(tables)}, but offsets {sorted(offsets)}.")
    for name, table in tables.items():
        if table.shape[1] != offsets[name].max_neighbors:
            raise ValueError(f"'{name}' has {offsets[name].max_neighbors} neighbors.")
    return tables


def mismatch(actual: Data, expected: Data, tolerance: float = 0.0) -> str | None:
    """How data differs from the expected data, or `None`. A NaN is equal to a NaN.

    Args:
        actual: The data to check.
        expected: The expected data, of the same type.
        tolerance: The accepted relative error of floating-point values.
    """
    if isinstance(expected, tuple):
        assert isinstance(actual, tuple) and len(actual) == len(expected)
        parts = (mismatch(a, e, tolerance) for a, e in zip(actual, expected, strict=True))
        return next((part for part in parts if part is not None), None)
    if isinstance(expected, FieldData):
        assert isinstance(actual, FieldData)
        a, e = actual.values, expected.values
        if (actual.start, a.shape) != (expected.start, e.shape):
            return f"elements from {actual.start} with shape {a.shape}"
    else:
        a, e = np.asarray(actual), np.asarray(expected)
    if a.dtype != e.dtype:
        return f"values of type {a.dtype} instead of {e.dtype}"
    if e.dtype.kind == "f":
        equal = np.allclose(a, e, rtol=tolerance, atol=0.0, equal_nan=True)
    else:
        equal = np.array_equal(a, e)
    return None if equal else f"{a.tolist()} instead of {e.tolist()}"

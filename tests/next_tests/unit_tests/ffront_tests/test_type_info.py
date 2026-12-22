# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

from gt4py.next.ffront import type_info as ffront_type_info
from gt4py.next.type_system import type_specifications as ts

float_type = ts.ScalarType(kind=ts.ScalarKind.FLOAT64)
int_type = ts.ScalarType(kind=ts.ScalarKind.INT32)


def test_named_collections_to_tuple_types_leaf():
    assert ffront_type_info.named_collections_to_tuple_types(float_type) == float_type


def test_named_collections_to_tuple_types_nested():
    named_collection_type = ts.NamedCollectionType(
        types=[float_type, ts.TupleType(types=[int_type, float_type])],
        keys=["x", "y"],
        original_python_type="some.module:SomeClass",
    )
    type_ = ts.TupleType(types=[int_type, named_collection_type])

    result = ffront_type_info.named_collections_to_tuple_types(type_)

    assert result == ts.TupleType(
        types=[
            int_type,
            ts.TupleType(types=[float_type, ts.TupleType(types=[int_type, float_type])]),
        ]
    )
    assert type(result.types[1]) is ts.TupleType


def test_named_collections_to_tuple_types_empty_tuple():
    assert ffront_type_info.named_collections_to_tuple_types(
        ts.TupleType(types=[])
    ) == ts.TupleType(types=[])

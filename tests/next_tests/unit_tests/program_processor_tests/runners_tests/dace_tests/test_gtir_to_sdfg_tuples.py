# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Test the helpers of the dace lowering which deal with (nested) tuples."""

import dace
import pytest
from dace.sdfg import nodes as dace_nodes

from gt4py.next import common as gtx_common
from gt4py.next.iterator.ir_utils import ir_makers as im
from gt4py.next.program_processors.runners.dace.lowering import (
    gtir_to_sdfg,
    gtir_to_sdfg_lambda,
    gtir_to_sdfg_types,
)
from gt4py.next.type_system import type_specifications as ts


IDim = gtx_common.Dimension("IDim")
INT = ts.ScalarType(kind=ts.ScalarKind.INT32)
FLOAT = ts.ScalarType(kind=ts.ScalarKind.FLOAT64)


def _node(name: str) -> dace_nodes.AccessNode:
    return dace_nodes.AccessNode(name)


def _data(name: str) -> gtir_to_sdfg_types.FieldopData:
    return gtir_to_sdfg_types.FieldopData(_node(name), INT, ())


def _symbolic(name: str) -> gtir_to_sdfg_types.SymbolicData:
    return gtir_to_sdfg_types.SymbolicData(INT, dace.symbolic.symbol(name))


def test_flatten_tuple_args():
    d0, d1, d2 = _data("d0"), _data("d1"), _data("d2")
    s0, s1 = _symbolic("s0"), _symbolic("s1")
    tuple_type = ts.TupleType(
        types=[INT, ts.TupleType(types=[INT, ts.TupleType(types=[INT, INT])])]
    )

    data_args, symb_args = gtir_to_sdfg.flatten_tuple_args(
        [
            (im.sym("a", INT), d0),
            (im.sym("t", tuple_type), (s0, (d1, (s1, d2)))),
            (im.sym("n", INT), s1),
            (im.sym("e", ts.TupleType(types=[])), ()),
            (im.sym("z", INT), None),
        ]
    )

    assert data_args == {"a": d0, "t_1_0": d1, "t_1_1_1": d2, "z": None}
    assert symb_args == {"t_0": s0, "t_1_1_0": s1, "n": s1}
    assert list(data_args) == ["a", "t_1_0", "t_1_1_1", "z"]


def test_flatten_tuple_args_accepts_single_pass_iterable():
    d0, s0 = _data("d0"), _symbolic("s0")
    tuple_type = ts.TupleType(types=[INT, INT])

    data_args, symb_args = gtir_to_sdfg.flatten_tuple_args(
        iter([(im.sym("t", tuple_type), (d0, s0))])
    )

    assert data_args == {"t_0": d0}
    assert symb_args == {"t_1": s0}


@pytest.mark.parametrize("args", [(_data("d0"),), (_data("d0"), _data("d1"), _data("d2"))])
def test_flatten_tuple_args_mismatching_length(args):
    tuple_type = ts.TupleType(types=[INT, INT])

    with pytest.raises(ValueError):
        gtir_to_sdfg.flatten_tuple_args([(im.sym("t", tuple_type), args)])


def _iterator(name: str, dtype: ts.ScalarType) -> gtir_to_sdfg_lambda.IteratorExpr:
    return gtir_to_sdfg_lambda.IteratorExpr(_node(name), dtype, [(IDim, 0)], {})


def _memlet(name: str, dtype: ts.ScalarType) -> gtir_to_sdfg_lambda.MemletExpr:
    return gtir_to_sdfg_lambda.MemletExpr(
        _node(name), ts.FieldType(dims=[IDim], dtype=dtype), dace.subsets.Range.from_string("0")
    )


def _value(name: str, dtype: ts.ScalarType) -> gtir_to_sdfg_lambda.ValueExpr:
    return gtir_to_sdfg_lambda.ValueExpr(_node(name), dtype)


def test_get_tuple_type():
    data = (
        _iterator("a", FLOAT),
        (_memlet("b", INT), (_value("c", FLOAT), ()), _value("d", INT)),
    )

    assert gtir_to_sdfg_lambda.get_tuple_type(data) == ts.TupleType(
        types=[
            ts.FieldType(dims=[IDim], dtype=FLOAT),
            ts.TupleType(types=[INT, ts.TupleType(types=[FLOAT, ts.TupleType(types=[])]), INT]),
        ]
    )

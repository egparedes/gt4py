# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""
Reloading a module that declares dimensions gives the same dimensions.

A notebook cell re-run declares a dimension again: a new class, which compares equal to the
first one because it has the same spec. A field built before the re-run therefore works with a
program declared after it. The dimensions come from another module, `_redefinable_dims`, which
is reloaded (the "re-run") after the field was built.
"""

import importlib

import numpy as np
import pytest

import gt4py.next as gtx
from gt4py.next import common

from . import _redefinable_dims as dims


# --- the first run
_NAMES = ("IHalfDim", "IDim", "KDim", "Vertex", "V2EDim")
first_classes = {name: getattr(dims, name) for name in _NAMES}
first_i = gtx.as_field([first_classes["IDim"]], np.ones(4))

# --- the re-run: the same dimensions; everything below is declared on its classes
dims = importlib.reload(dims)
IDim = dims.IDim


@gtx.field_operator
def fop(x: gtx.Field[gtx.Dims[IDim], gtx.float64]) -> gtx.Field[gtx.Dims[IDim], gtx.float64]:
    return x + 1.0


@gtx.program
def prog(x: gtx.Field[gtx.Dims[IDim], gtx.float64], y: gtx.Field[gtx.Dims[IDim], gtx.float64]):
    fop(x, out=y)


def test_reload_gives_equal_classes():
    for name, first_class in first_classes.items():
        assert getattr(dims, name) is not first_class
        assert getattr(dims, name) == first_class
        assert hash(getattr(dims, name)) == hash(first_class)
    # the reloaded pair is linked to itself, and is equal to the first pair
    assert IDim.dual is dims.IHalfDim and IDim.dual == first_classes["IHalfDim"]
    assert common.flip_staggered(first_classes["IDim"].spec) == dims.IHalfDim.spec
    assert first_i.domain.dims == (IDim,)


@pytest.mark.parametrize(
    "backend", [None, gtx.itir_python, gtx.gtfn_cpu], ids=["embedded", "roundtrip", "gtfn_cpu"]
)
def test_program(backend):
    out = gtx.as_field([IDim], np.zeros(4))
    prog.with_backend(backend)(first_i, out, offset_provider={})
    assert np.allclose(out.asnumpy(), 2.0)

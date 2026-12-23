# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause


# rule: type-annotation
# expect: reject
# status: implemented

import typing

import gt4py.next as gtx


T = typing.TypeVar("T")


@gtx.field_operator
def entry(x: T) -> T:
    return x

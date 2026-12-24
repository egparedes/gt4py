# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: type-named-collection
# expect: accept
# status: implemented
# returns: int64

from typing import NamedTuple

import gt4py.next as gtx
from gt4py.next import float64, int64


class Pair(NamedTuple):
    a: int64
    b: float64


@gtx.field_operator
def entry(p: Pair) -> int64:
    return p.a

# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause


# rule: lit-capture
# expect: accept
# status: proposed
# tracking: draft:13-literal-typing
# symptoms: DSLError: Could not promote 'int64' and 'int32' to common type in call to '\+'
# returns: int64

import enum

import gt4py.next as gtx
from gt4py.next import int64


class Levels(enum.IntEnum):
    TOP = 2


@gtx.field_operator
def entry(k: int64) -> int64:
    return k + Levels.TOP

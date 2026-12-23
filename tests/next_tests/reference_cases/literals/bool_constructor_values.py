# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: lit-constructor
# expect: accept
# status: implemented
# markers: uses_bool_constructor

import gt4py.next as gtx
from gt4py.next import bool  # noqa: A004 [builtin-import-shadowing]: the dtype constructor
from next_tests.integration_tests.cases_utils import IDim

BField = gtx.Field[gtx.Dims[IDim], bool]


@gtx.field_operator
def entry(x: BField) -> BField:
    return x ^ ~bool(True)


EXAMPLES = [((True,), True), ((False,), False)]

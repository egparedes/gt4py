# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause
import sys

import pytest


@pytest.fixture(autouse=True)
def restore_recursion_limit():
    # `TraceShifts.trace_stencil` leaves the limit at 100000000 if it raises, and then a deep
    # recursion in a later test of the same process uses up the memory of the machine.
    limit = sys.getrecursionlimit()
    yield
    sys.setrecursionlimit(limit)

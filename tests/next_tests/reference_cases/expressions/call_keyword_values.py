# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: expr-call
# expect: accept
# status: implemented

import gt4py.next as gtx
from gt4py.next import int64
from next_tests.integration_tests.cases_utils import IDim

IField = gtx.Field[gtx.Dims[IDim], int64]


@gtx.field_operator
def difference(x: IField, y: IField) -> IField:
    return x - y


@gtx.field_operator
def entry(a: IField, b: IField) -> IField:
    return difference(y=a, x=b)


EXAMPLES = [((1, 5), 4), ((7, -2), -9)]

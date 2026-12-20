# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# ruff: noqa: E741  # Keep the committee's workload definitions unchanged for comparability.

"""Workloads for the tree benchmarks: a real lowered GTIR program, synthetic IR and value trees."""

import gt4py.next as gtx
from gt4py.next import float64, where
from gt4py.next.iterator import ir as itir
from gt4py.next.iterator.ir_utils import ir_makers as im


I = gtx.Dimension("I")
J = gtx.Dimension("J")
K = gtx.Dimension("K", kind=gtx.DimensionKind.VERTICAL)
Ioff = gtx.FieldOffset("Ioff", source=I, target=(I,))
Joff = gtx.FieldOffset("Joff", source=J, target=(J,))
IJKField = gtx.Field[[I, J, K], float64]


@gtx.field_operator
def lap(f: IJKField) -> IJKField:
    return -4.0 * f + f(I + 1) + f(I - 1) + f(J + 1) + f(J - 1)


@gtx.field_operator
def flux(f: IJKField, l: IJKField) -> tuple[IJKField, IJKField]:
    fx = l(I + 1) - l
    fy = l(J + 1) - l
    fx = where(fx * (f(I + 1) - f) > 0.0, 0.0, fx)
    fy = where(fy * (f(J + 1) - f) > 0.0, 0.0, fy)
    return fx, fy


@gtx.field_operator
def hdiff(f: IJKField, coeff: IJKField) -> tuple[IJKField, tuple[IJKField, IJKField]]:
    l = lap(f)
    fx, fy = flux(f, l)
    out = f - coeff * (fx - fx(I - 1) + fy - fy(J - 1))
    l2 = lap(out)
    gx, gy = flux(out, l2)
    out2 = out - coeff * (gx - gx(I - 1) + gy - gy(J - 1))
    return out2, (fx + gx, fy + gy)


@gtx.program
def hdiff_prog(f: IJKField, coeff: IJKField, out: IJKField, ox: IJKField, oy: IJKField):
    hdiff(f, coeff, out=(out, (ox, oy)))


def real_gtir() -> itir.Program:
    return hdiff_prog.gtir


def synthetic_expr(n_leaves: int, balanced: bool = True) -> itir.Expr:
    """Binary `plus` call tree with `n_leaves` SymRef leaves (balanced, or a left-deep chain)."""
    leaves = [im.ref(f"x{i}") for i in range(n_leaves)]
    if not balanced:
        e = leaves[0]
        for l in leaves[1:]:
            e = im.plus(e, l)
        return e
    while len(leaves) > 1:
        nxt = [im.plus(a, b) for a, b in zip(leaves[::2], leaves[1::2])]
        if len(leaves) % 2:
            nxt.append(leaves[-1])
        leaves = nxt
    return leaves[0]


def nested_tuple(width: int, depth: int, leaf=1.0):
    """Tuple tree with `width**depth` leaves."""
    if depth == 0:
        return leaf
    return tuple(nested_tuple(width, depth - 1, leaf) for _ in range(width))


@gtx.field_operator
def smooth(f: IJKField, coeff: IJKField) -> tuple[IJKField, IJKField]:
    l = lap(f)
    fx, fy = flux(f, l)
    return f - coeff * (fx - fx(I - 1) + fy - fy(J - 1)), l


@gtx.program
def smooth_prog(f: IJKField, coeff: IJKField, out: IJKField, ol: IJKField):
    smooth(f, coeff, out=(out, ol))


def small_gtir() -> itir.Program:
    return smooth_prog.gtir

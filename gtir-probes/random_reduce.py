# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# ruff: noqa
"""usage: random_reduce.py IMPL REGEX FILE: delete parts of a program while the failure stays (delta debugging on the IR)"""

import re
import sys
import warnings


sys.path.insert(0, "tests")
warnings.filterwarnings("ignore")
from gt4py import eve
from gt4py.next.iterator import ir
from gt4py.next.iterator.pretty_printer import pformat

from next_tests.gtir_reference import backends, passes, programs, random_programs as rp


impl, rx, f = sys.argv[1:]
t = open(f).read().split("\n####")[0]
head, src = t.split("\n\n", 1)


def fails(text):
    try:
        e = rp.load(text).execution
    except Exception:
        return False
    try:
        if impl in passes.PIPELINES:
            passes.check(e, passes.PIPELINES[impl])
        else:
            programs.check_results(e, backends.run(impl, e))
    except Exception as x:
        return bool(re.search(rx, f"{type(x).__name__}: {x}"))
    return False


assert fails(t)
from gt4py.next.iterator.pretty_parser import pparse


prog = pparse(src)


def candidates(node):
    """replacements of an expression by one of its parts"""
    for c in node.walk_values():
        if (
            c is not node
            and isinstance(c, (ir.Expr,))
            and not isinstance(c, (ir.Lambda, ir.AxisLiteral, ir.OffsetLiteral))
        ):
            yield c
    if isinstance(node, ir.FunCall):
        yield (
            ir.Literal(
                value="1",
                type=__import__(
                    "gt4py.next.type_system.type_specifications", fromlist=["x"]
                ).ScalarType(kind=5),
            )
            if False
            else None
        )


def replace(root, old, new):
    class R(eve.NodeTranslator):
        def visit(self, n, **k):
            return new if n is old else super().visit(n, **k)

    return R().visit(root)


def text(p):
    return head + "\n\n" + pformat(p) + "\n"


changed = True
while changed:
    changed = False
    # drop statements
    for i in range(len(prog.body)):
        if len(prog.body) > 1:
            q = ir.Program(
                id=prog.id,
                function_definitions=prog.function_definitions,
                params=prog.params,
                declarations=prog.declarations,
                body=[s for j, s in enumerate(prog.body) if j != i],
            )
            if fails(text(q)):
                prog = q
                changed = True
                break
    if changed:
        continue
    nodes = [n for n in prog.walk_values() if isinstance(n, ir.FunCall)]
    nodes.sort(key=lambda n: -len(pformat(n)))
    for n in nodes:
        size = len(pformat(n))
        for c in sorted((c for c in candidates(n) if c is not None), key=lambda c: len(pformat(c))):
            if len(pformat(c)) >= size:
                continue
            try:
                q = replace(prog, n, c)
                ok = fails(text(q))
            except Exception:
                ok = False
            if ok:
                prog = q
                changed = True
                break
        if changed:
            break
print(head[:3000])
print()
print(pformat(prog))

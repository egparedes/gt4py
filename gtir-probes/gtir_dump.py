# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# ruff: noqa
"""pytest plugin: record the GTIR that reaches a backend, before and after the gtfn pass pipeline."""

import json, os, collections, warnings
from gt4py.next.iterator import ir as itir, builtins
from gt4py.next.iterator.transforms import pass_manager
from gt4py.next.program_processors.runners import roundtrip

OUT = os.environ["GTIR_DUMP"]
CUR = [""]


def feats(p):
    c = collections.Counter()
    for n in p.walk_values():
        if isinstance(n, itir.Node):
            c["node:" + type(n).__name__] += 1
        if isinstance(n, itir.SymRef) and n.id in builtins.BUILTINS:
            c["bi:" + n.id] += 1
        if isinstance(n, itir.FunCall) and isinstance(n.fun, itir.SymRef):
            a = n.args
            if n.fun.id == "as_fieldop":
                c["as_fieldop:domain" if len(a) == 2 else "as_fieldop:nodomain"] += 1
            if n.fun.id == "shift":
                c[
                    "shift:static"
                    if all(
                        isinstance(x, (itir.OffsetLiteral, itir.CartesianOffset, itir.Literal))
                        for x in a
                    )
                    else "shift:dynamic"
                ] += 1
                if len(a) > 2:
                    c["shift:multi"] += 1
            if n.fun.id == "reduce":
                c["reduce:builtin" if isinstance(a[0], itir.SymRef) else "reduce:lambda"] += 1
            if n.fun.id == "neighbors":
                c["neighbors:ref" if isinstance(a[1], itir.SymRef) else "neighbors:expr"] += 1
            if n.fun.id == "scan":
                c["scan:init=" + type(a[2]).__name__] += 1
        if isinstance(n, itir.SetAt):
            c["setat:target=" + type(n.target).__name__] += 1
            r = {s.id for s in n.expr.walk_values().if_isinstance(itir.SymRef)}
            t = {s.id for s in n.target.walk_values().if_isinstance(itir.SymRef)}
            if (r & t) - set(builtins.BUILTINS):
                c["setat:aliasing-by-name"] += 1
        if isinstance(n, itir.FunctionDefinition):
            c["fundef"] += 1
    return dict(c)


_orig = roundtrip.Roundtrip.__call__


def patched(self, inp):
    rec = {"test": CUR[0], "text": str(inp.data), "pre": feats(inp.data)}
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            rec["post"] = feats(
                pass_manager.apply_common_transforms(
                    inp.data,
                    extract_temporaries=True,
                    unroll_reduce=True,
                    offset_provider=inp.args.offset_provider,
                )
            )
    except Exception as e:
        rec["post_error"] = f"{type(e).__name__}: {e}"[:200]
    with open(f"{OUT}.{os.getpid()}", "a") as f:
        f.write(json.dumps(rec) + "\n")
    return _orig(self, inp)


roundtrip.Roundtrip.__call__ = patched


def pytest_runtest_setup(item):
    CUR[0] = item.nodeid

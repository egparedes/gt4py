# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# ruff: noqa
"""Probe: run textual GTIR on every CPU implementation."""

import atexit, os, shutil, sys, tempfile, warnings, traceback, multiprocessing as mp, json

_CACHE = tempfile.mkdtemp(prefix="gtir-probes-")
atexit.register(shutil.rmtree, _CACHE, ignore_errors=True)
os.environ["GT4PY_BUILD_CACHE_DIR"] = _CACHE
warnings.simplefilter("ignore")
import numpy as np
import gt4py.next as gtx
from gt4py.next import common, constructors
from gt4py.next.iterator import ir as itir
from gt4py.next.iterator.pretty_parser import pparse
from gt4py.next.iterator.type_system import inference
from gt4py.next.otf import arguments
from gt4py.next.type_system import type_specifications as ts, type_translation as tt
from gt4py.next.program_processors.runners import gtfn, roundtrip, dace as d

I = gtx.Dimension("IDim")
J = gtx.Dimension("JDim")
K = gtx.Dimension("KDim", kind=common.DimensionKind.VERTICAL)
V = gtx.Dimension("Vertex")
E = gtx.Dimension("Edge")
V2E = gtx.Dimension("V2E", kind=common.DimensionKind.LOCAL)
IMPLS = {
    "roundtrip": roundtrip.default,
    "rt_notransf": roundtrip.no_transforms,
    "gtir": roundtrip.gtir,
    "gtfn": gtfn.run_gtfn,
    "gtfn_notransf": gtfn.run_gtfn_no_transforms,
    "dace": d.run_dace_cpu,
    "dace_noopt": d.run_dace_cpu_noopt,
}


def fld(dims, start, vals, dtype):
    a = np.asarray(vals, dtype=dtype)
    return gtx.as_field(
        gtx.domain({dm: (s, s + n) for dm, s, n in zip(dims, start, a.shape)}), a.copy()
    )


def op(tbl, skip=None):
    return {"V2E": gtx.as_connectivity([V, V2E], E, np.asarray(tbl, np.int32), skip_value=skip)}


full = [[0, 1], [1, 2], [2, 0]]
sk = [[0, 1], [1, -1], [-1, -1]]


def flat(x):
    return [y for e in x for y in flat(e)] if isinstance(x, tuple) else [x]


def run(impl, text, mk):
    args, op = mk()
    prog = pparse(text)
    for p, a in zip(prog.params, args, strict=True):
        p.type = tt.from_value(a)
    cta = arguments.CompileTimeArgs.from_concrete(*args, offset_provider=op)
    ex = IMPLS[impl].compile(prog, cta)
    ex(*args, offset_provider=op)
    return [
        np.asarray(f.asnumpy()).tolist() if hasattr(f, "asnumpy") else f
        for f in flat(args[-1:] if not isinstance(args[-1], tuple) else args[-1])
    ]


def _child(q, impl, text, mk):
    sys.stdout = open(os.devnull, "w")
    os.dup2(os.open(os.devnull, os.O_WRONLY), 2)
    try:
        q.put(("ok", run(impl, text, mk)))
    except BaseException as e:
        q.put(
            (
                "ERR",
                f"{type(e).__name__}: {str(e).strip().splitlines()[0][:110] if str(e).strip() else ''}",
            )
        )


PROBES = []


def probe(name, text, mk, impls=None):
    assert name not in {p[0] for p in PROBES}, f"duplicate probe '{name}'"
    PROBES.append((name, text, mk, list(impls or IMPLS)))


def _one(job):
    n, text, mk, impl = job
    ctx = mp.get_context("fork")
    q = ctx.Queue()
    p = ctx.Process(target=_child, args=(q, impl, text, mk))
    p.start()
    import queue, time

    t0 = time.time()
    r = None
    while r is None:
        dead = not p.is_alive()
        try:
            r = q.get(timeout=0.5)
        except queue.Empty:
            if dead:
                r = (f"CRASH exit={p.exitcode}", "")
            elif time.time() - t0 > 50:
                r = ("TIMEOUT", "")
    p.join(5)
    if p.is_alive():
        p.kill()
    return r


def main(workers=4):
    from concurrent.futures import ThreadPoolExecutor

    jobs = [(n, t, m, i) for n, t, m, impls in PROBES for i in impls]
    with ThreadPoolExecutor(workers) as ex:
        res = dict(zip([(j[0], j[3]) for j in jobs], ex.map(_one, jobs)))
    for n, t, m, impls in PROBES:
        print(f"\n## {n}\n   {' '.join(t.split())}")
        groups = {}
        for i in impls:
            groups.setdefault((res[n, i][0], str(res[n, i][1])), []).append(i)
        for r, who in groups.items():
            print(f"   {r[0]:4s} {r[1]}   <- {', '.join(who)}")

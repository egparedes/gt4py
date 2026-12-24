# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# ruff: noqa
"""Search for defects with random GTIR programs, group the failures and keep the shortest.

usage: OUT=DIRECTORY random_search.py CHECK SEED N [without,...]: CHECK is a backend, a sequence of passes or `static`.
"""

import collections
import os
import pathlib
import re
import sys
import time


sys.path.insert(0, "tests")
sys.setrecursionlimit(8000)
import warnings


warnings.filterwarnings("ignore")
from hypothesis import HealthCheck, Phase, given, seed, settings

from gt4py.next.iterator import ir
from gt4py.next.iterator.pretty_parser import pparse
from gt4py.next.iterator.pretty_printer import pformat
from gt4py.next.iterator.type_system import inference

from next_tests.gtir_reference import (
    backends,
    passes,
    profiles,
    programs,
    random_programs as rp,
    type_checker,
)


check, sd, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
extra = sys.argv[4] if len(sys.argv) > 4 else ""
without = (
    tuple(filter(None, extra[1:].split(",")))
    if extra.startswith("=")
    else (*rp.excluded(check), *filter(None, extra.split(",")))
)
out = pathlib.Path(os.environ["OUT"])
out.mkdir(exist_ok=True)
import traceback


def key(e):
    c = e
    while isinstance(c, passes.ChangedMeaning) and c.__cause__:
        c = c.__cause__
    fr = [
        f
        for f in traceback.extract_tb(e.__traceback__)
        if "src/gt4py" in f.filename and "/eve/" not in f.filename
    ]
    loc = f"{pathlib.Path(fr[-1].filename).name}:{fr[-1].lineno}" if fr else ""
    m = (str(e).splitlines() or [""])[0]
    return (
        type(e).__name__
        + ": "
        + re.sub(r"\d+(\.\d+)?", "N", re.sub(r"\[.*", "", m))[:90]
        + " @"
        + loc
    )


def run(p):
    e = p.execution
    if check == "static":
        assert pparse(pformat(e.program)) == e.program, "print"
        t = inference.infer(e.program, offset_provider_type=e.offsets)
        a = [s.expr.type for s in t.walk_values().if_isinstance(ir.SetAt)]
        b = type_checker.check_program(e.program, e.offsets)
        assert a == b, "types"
    elif check in passes.PIPELINES:
        passes.check(e, passes.PIPELINES[check])
    else:
        programs.check_results(e, backends.run(check, e))


stats = collections.Counter()
best = {}
if os.environ.get("KEY"):

    @seed(sd)
    @settings(
        max_examples=n,
        database=None,
        deadline=None,
        phases=[Phase.generate, Phase.shrink],
        suppress_health_check=list(HealthCheck),
        report_multiple_bugs=False,
    )
    @given(rp.random_programs(without))
    def t(p):
        try:
            run(p)
        except Exception as e:
            if re.search(os.environ["KEY"], key(e)):
                best["x"] = (str(e), p.text, key(e))
                raise RuntimeError("found")

    try:
        t()
    except BaseException:
        pass
    if best:
        m, x, k = best["x"]
        print("=====", k)
        print(x[-6000:])
        print(m[:2500])
    else:
        print("not found", os.environ["KEY"])
    sys.exit()


@seed(sd)
@settings(
    max_examples=n,
    database=None,
    deadline=None,
    phases=[Phase.generate],
    suppress_health_check=list(HealthCheck),
)
@given(rp.random_programs(without))
def t(p):
    try:
        run(p)
        stats["ok"] += 1
    except Exception as e:
        m = str(e).split("\n")[0]
        k = type(e).__name__ + ": " + re.sub(r"\d+(\.\d+)?", "N", re.sub(r"\[.*", "", m))[:110]
        u = (
            profiles.unclaimed_constructs(
                e and p.execution.program,
                {
                    "passes-gtfn": "gtfn",
                    "passes-fieldview": "gtir",
                    "passes-scan-fusion": "dace",
                    "static": "interpreter",
                }.get(check, check),
            )
            if check != "static"
            else set()
        )
        if u:
            k = "[unclaimed] " + k
        stats[k] += 1
        if k not in best or len(p.text) < len(best[k][1]):
            best[k] = (str(e), p.text)


t0 = time.time()
t()
print(f"## {check} seed {sd}: {time.time() - t0:.0f} s")
for k, c in stats.most_common():
    print(c, k)
for i, (k, (m, x)) in enumerate(best.items()):
    (out / f"{check}-{sd}-{i}.gtir").write_text(f"{x}\n#### {k}\n{m[:3000]}\n")
    print("=====", k, f"{check}-{sd}-{i}")
    print(x.split("\n\n", 1)[1][:700])

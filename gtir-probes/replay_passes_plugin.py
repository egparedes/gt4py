# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""pytest plugin: run the programs of the tests on the reference interpreter as well.

GTIR_REPLAY is the prefix of the files with one JSON record per execution on `roundtrip`.
"""

import json
import os
import signal
import time
import traceback

import numpy as np

from gt4py.next import common
from gt4py.next.program_processors.runners import roundtrip
from gt4py.next.type_system import type_specifications as ts


OUT = os.environ["GTIR_REPLAY"]
LIMIT = int(os.environ.get("GTIR_REPLAY_SECONDS", "60"))
CUR = [""]
PROGRAMS = {}
RUNS = {}
MAX_RUNS = int(os.environ.get("GTIR_REPLAY_RUNS", "1000000"))


class TooSlow(Exception):
    pass


def to_data(value, type_):
    from next_tests.gtir_reference import data

    if isinstance(type_, ts.TupleType):
        return tuple(to_data(v, t) for v, t in zip(value, type_.types, strict=True))
    if isinstance(type_, ts.FieldType):
        assert isinstance(value, common.Field), type(value)
        dims = tuple(value.domain.dims)
        assert dims == tuple(type_.dims), (dims, type_.dims)
        start = tuple(int(r.start) for r in value.domain.ranges)
        return data.FieldData(dims, start, np.array(value.asnumpy()))
    return np.dtype(type_.kind.name.lower()).type(value)


def close(a, b):
    if isinstance(a, tuple):
        return all(map(close, a, b))
    x, y = (getattr(v, "values", v) for v in (a, b))
    x, y = np.asarray(x), np.asarray(y)
    if x.dtype != y.dtype or x.shape != y.shape:
        return False
    if x.dtype.kind == "f":
        return bool(
            np.allclose(
                x, y, rtol=1e-6 if x.dtype.itemsize == 4 else 1e-12, atol=1e-12, equal_nan=True
            )
        )
    return bool(np.array_equal(x, y))


def replay(program, args, offset_provider, run):
    from next_tests.gtir_reference import interpreter
    from next_tests.gtir_reference.undefined import Undefined

    rec = {"test": CUR[0]}
    names = [str(p.id) for p in program.params]
    try:
        tables = {
            k: np.array(v.asnumpy())
            for k, v in offset_provider.items()
            if common.is_neighbor_table(v)
        }
        types = {
            k: v.__gt_type__() for k, v in offset_provider.items() if common.is_neighbor_table(v)
        }
        before = {
            n: to_data(a, p.type) for n, a, p in zip(names, args, program.params, strict=True)
        }
    except Exception as e:
        rec["result"] = f"CONVERT {type(e).__name__}: {e}"[:300]
        run()
        return rec
    run()
    after = {n: to_data(a, p.type) for n, a, p in zip(names, args, program.params, strict=True)}

    def alarm(*_):
        raise TooSlow

    old = signal.signal(signal.SIGALRM, alarm)
    signal.alarm(LIMIT)
    t = time.time()
    try:
        shared = {}
        for i, name in enumerate(names):
            for j in range(i):
                if args[i] is args[j] and isinstance(args[i], common.Field):
                    shared.setdefault(name, names[j])
        rec["shared"] = shared
        inputs = {n: v for n, v in before.items() if n not in shared}
        mine = interpreter.run(program, types, tables, inputs, {}, shared)
        wrong = [n for n in inputs if not close(mine[n], after[n])]
        if not wrong:
            import sys as _sys

            from next_tests.gtir_reference import passes, programs

            ex = programs.Execution(
                program=program,
                offsets=types,
                tables=tables,
                inputs=inputs,
                outputs=dict(mine),
                tolerance=1e-6,
                shared=shared,
            )
            ex = __import__("dataclasses").replace(ex, outputs={})

            def compare(_, results):
                bad = [n for n in inputs if not close(mine[n], results[n])]
                if bad:
                    raise programs.WrongResult(
                        f"{bad}: {str(results[bad[0]])[:300]} instead of {str(mine[bad[0]])[:300]}"
                    )

            old_check, programs.check_results = programs.check_results, compare
            rec["passes"] = {}
            try:
                for name, trafo in passes.PIPELINES.items():
                    lim = _sys.getrecursionlimit()
                    try:
                        passes.check(ex, trafo)
                        rec["passes"][name] = "ok"
                    except TooSlow:
                        rec["passes"][name] = "SLOW"
                        signal.alarm(LIMIT)
                    except Exception as e:
                        rec["passes"][name] = f"{type(e).__name__}: {e}"[:6000]
                    finally:
                        _sys.setrecursionlimit(lim)
            finally:
                programs.check_results = old_check
        rec["result"] = "same" if not wrong else f"DIFFERENT {wrong}"
        if wrong:
            rec["mine"], rec["theirs"] = (
                {n: str(d[n])[:1500] for n in wrong} for d in (mine, after)
            )
    except Undefined as e:
        rec["result"] = f"UNDEFINED {e}"[:400]
    except TooSlow:
        rec["result"] = "SLOW"
    except Exception as e:
        rec["result"] = f"CRASH {type(e).__name__}: {e}"[:400]
        rec["trace"] = traceback.format_exc()[-1200:]
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old)
    rec["seconds"] = round(time.time() - t, 2)
    if rec["result"] != "same":
        rec["program"] = str(program)
    return rec


_call, _load = roundtrip.Roundtrip.__call__, roundtrip.RoundtripArtifact.load


def patched_call(self, inp):
    artifact = _call(self, inp)
    PROGRAMS[artifact.source_code] = inp.data
    return artifact


def patched_load(self, *a, **k):
    fun = _load(self, *a, **k)
    program = PROGRAMS.get(self.source_code)
    if program is None:
        return fun

    def wrapped(*args, offset_provider, **kwargs):
        RUNS[self.source_code] = RUNS.get(self.source_code, 0) + 1
        if RUNS[self.source_code] > MAX_RUNS:
            return fun(*args, offset_provider=offset_provider, **kwargs)
        result = []
        rec = replay(
            program,
            args,
            offset_provider,
            lambda: result.append(fun(*args, offset_provider=offset_provider, **kwargs)),
        )
        with open(f"{OUT}.{os.getpid()}", "a") as f:
            f.write(json.dumps(rec) + "\n")
        return result[0]

    return wrapped


roundtrip.Roundtrip.__call__ = patched_call
roundtrip.RoundtripArtifact.load = patched_load


def pytest_runtest_setup(item):
    CUR[0] = item.nodeid

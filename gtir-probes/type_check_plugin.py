# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

import json
import os
import traceback

from gt4py.next import common
from gt4py.next.iterator.type_system import inference
from gt4py.next.program_processors.runners import roundtrip


OUT = os.environ["GTIR_CHECK"]
CUR = [""]
_orig = roundtrip.Roundtrip.__call__


def patched(self, inp):
    from next_tests.gtir_reference import type_checker as tc

    prog = inp.data
    op = inp.args.offset_provider
    rec = {"test": CUR[0]}
    try:
        op_t = {k: v for k, v in common.offset_provider_to_type(op).items()}
        try:
            mine = tc.check_program(prog, op_t)
            rec["mine"] = "ok"
        except tc.IllTyped as e:
            rec["mine"] = f"ILL {e}"
        except Exception as e:
            rec["mine"] = f"CRASH {type(e).__name__} {e} {traceback.format_exc()[-500:]}"
        if rec["mine"] == "ok":
            inf = inference.infer(prog, offset_provider_type=op_t)
            types = [s.expr.type for s in inf.body]
            rec["same"] = [str(t) for t in types] == [str(t) for t in mine]
            if not rec["same"]:
                rec["types"] = [list(map(str, types)), list(map(str, mine))]
        if rec["mine"] != "ok":
            rec["text"] = str(prog)
            rec["params"] = {p.id: str(p.type) for p in prog.params}
    except Exception as e:
        rec["err"] = repr(e)
    with open(f"{OUT}.{os.getpid()}", "a") as f:
        f.write(json.dumps(rec) + "\n")
    return _orig(self, inp)


roundtrip.Roundtrip.__call__ = patched


def pytest_runtest_setup(item):
    CUR[0] = item.nodeid

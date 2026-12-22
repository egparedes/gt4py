# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# ruff: noqa
import json, glob, sys, collections

R = [json.loads(l) for f in glob.glob(sys.argv[1] + "/d.*") for l in open(f)]
print(len(R), "programs from", len({r["test"] for r in R}), "tests")


def tab(k):
    return collections.Counter(x for r in R if k in r for x in r[k])


a, p = tab("pre"), tab("post")
skip = {
    "bi:" + x
    for x in "arccos arccosh arcsin arcsinh arctan arctanh cos cosh sin sinh tan tanh exp log sqrt cbrt floor ceil trunc gamma isnan isinf isfinite".split()
}
print("feature: programs before -> after the gtfn passes")
print("; ".join(f"{k}: {a[k]}->{p[k]}" for k in sorted(set(a) | set(p)) if k not in skip))
from gt4py.next.iterator import builtins as b

print("never emitted by ffront:", sorted(x for x in b.BUILTINS if not a["bi:" + x]))
print(collections.Counter(r["post_error"][:110] for r in R if "post_error" in r))
print("a SetAt expression names its target:")
for r in R:
    if r["pre"].get("setat:aliasing-by-name"):
        print("  ", r["test"].split("::")[-1])

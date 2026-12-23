# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

import collections
import glob
import json
import sys


R = [json.loads(l) for f in glob.glob(sys.argv[1] + "/chk.*") for l in open(f)]
print(
    len(R),
    collections.Counter((r.get("mine", "")[:90].splitlines() or [""])[0] for r in R).most_common(
        30
    ),
)
print("same", collections.Counter(r.get("same") for r in R))
print("err", collections.Counter(r.get("err", "")[:200] for r in R))
seen = set()
d = 0
for r in R:
    if r.get("same") is False:
        if "Deferred" in r["types"][0][0]:
            d += 1
        else:
            print("TYPES", r["test"].split("::")[-1], r["types"])
    if r.get("mine", "ok") != "ok" and r["mine"][:60] not in seen:
        seen.add(r["mine"][:60])
        print(
            "##",
            r["test"].split("::")[-1],
            r["mine"],
            "\n",
            r.get("text", "")[:900],
            "\n",
            r.get("params"),
        )
print("inference deferred:", d)

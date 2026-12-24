# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause
"""The reference interpreter and the backends compute what the definition of GTIR says."""

import pytest

from gt4py.next.iterator import ir
from gt4py.next.iterator.type_system import inference

from next_tests import gtir_reference, reference_suite as core
from next_tests.gtir_reference import backends, interpreter, profiles, programs, type_checker
from next_tests.gtir_reference.undefined import Undefined


def _case_params(implementations, **kwargs):
    return [
        param
        for chapter in gtir_reference.SUITE.value_chapters
        for param in gtir_reference.case_params(chapter, implementations, **kwargs)
    ]


@pytest.mark.parametrize("case, implementation, deviation", _case_params(["interpreter"]))
def test_interpreter(case, implementation, deviation):
    execution = programs.load_execution(case)
    type_checker.check_program(execution.program, execution.offsets)

    def run():
        return interpreter.run(
            execution.program,
            execution.offsets,
            execution.tables,
            execution.inputs,
            execution.outputs,
            execution.shared,
        )

    if case.expect == "undefined":
        with pytest.raises(Undefined) as exc_info:
            run()
        assert exc_info.value.rule == case.extra.get("reason", case.rule)
    else:
        programs.check_results(execution, run())


@pytest.mark.parametrize("case, implementation, deviation", _case_params(["inference"]))
def test_inference(case, implementation, deviation):
    program, offsets = programs.load_program(case)
    with core.known_deviation(deviation):
        inferred = inference.infer(program, offset_provider_type=offsets)
        types = [stmt.expr.type for stmt in inferred.walk_values().if_isinstance(ir.SetAt)]
        assert types == type_checker.check_program(program, offsets)


# A program with an undefined result can end the process on a compiled backend.
@pytest.mark.parametrize(
    "case, implementation, deviation", _case_params(backends.BACKENDS, expects=["accept"])
)
def test_backend(case, implementation, deviation, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # DaCe writes an invalid graph to the working directory
    execution = programs.load_execution(case)
    unclaimed = profiles.unclaimed_constructs(execution.program, implementation)
    with core.known_deviation(deviation):
        try:
            results = backends.run(implementation, execution)
        except Exception:
            # A backend can reject what it does not claim, but not compute something else.
            if unclaimed:
                pytest.skip(f"'{implementation}' does not claim: {', '.join(sorted(unclaimed))}.")
            raise
        programs.check_results(execution, results)

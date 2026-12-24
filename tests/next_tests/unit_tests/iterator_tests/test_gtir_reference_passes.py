# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause
"""The transformations of GTIR do not change what a program computes."""

import dataclasses

import pytest

from next_tests import gtir_reference, reference_suite as core
from next_tests.gtir_reference import passes, profiles, programs


#: A case that each pass of the pass manager changes.
EXAMPLES = {
    "CollapseListGet": "semantics/list_get_after_missing",
    "CollapseTuple": "semantics/concat_where_parameter_bound",
    "CommonSubexpressionElimination": "scalars/divides_integer_intermediate",
    "ConstantFolding": "semantics/as_fieldop_scalar_only",
    "FuseMaps": "semantics/map_list_constant",
    "InlineLambdas": "semantics/as_fieldop_nested",
    "InlineScalar": "semantics/call_scalar_argument",
    "MergeLet": "semantics/call_nested_let",
    "NormalizeShifts": "semantics/shift_nested",
    "UnrollReduce": "semantics/list_field_local_reduce",
    "concat_where": "semantics/domain_set_empty",
    "dead_code_elimination": "semantics/as_fieldop_unread_argument_condition",
    "expand_tuple_maps": "semantics/map_tuple_tree",
    "fuse_as_fieldop": "semantics/set_at_tuple_one_domain",
    "global_tmps": "scalars/literal_types",
    "infer_domain": "semantics/program_shared_memory_input_and_target",
    "infer_domain_ops": "semantics/domain_set_empty",
    "inline_dynamic_shifts": "semantics/shift_computed_index_field",
    "inline_fundefs": "semantics/call_function_definition",
    "inline_lifts": "semantics/lift_can_deref",
    "prune_empty_concat_where": "semantics/domain_set_empty",
    "remove_broadcast": "semantics/broadcast_field",
}


def _case_params(implementations):
    return [
        param
        for chapter in gtir_reference.SUITE.value_chapters
        for param in gtir_reference.case_params(chapter, implementations, expects=["accept"])
    ]


@pytest.mark.parametrize("case, implementation, deviation", _case_params(passes.PIPELINES))
def test_pipeline(case, implementation, deviation):
    execution = programs.load_execution(case)
    claims = {"passes-gtfn": "gtfn", "passes-fieldview": "gtir", "passes-scan-fusion": "dace"}
    unclaimed = profiles.unclaimed_constructs(execution.program, claims[implementation])
    with core.known_deviation(deviation):
        try:
            passes.check(execution, passes.PIPELINES[implementation])
        except passes.ChangedMeaning:
            raise
        except Exception:
            # As a backend, a pass can reject what is not claimed, but not change its meaning.
            if unclaimed:
                pytest.skip(f"Not claimed: {', '.join(sorted(unclaimed))}.")
            raise


@pytest.mark.parametrize("case, implementation, deviation", _case_params(["passes-fieldview"]))
@pytest.mark.parametrize("name", passes.SINGLE_PASSES)
def test_single_pass(case, implementation, deviation, name):
    if deviation:
        pytest.skip("The passes before this one have a known defect in this case.")
    execution = programs.load_execution(case)
    provider = passes.offset_provider(execution)
    elaborated = passes.PIPELINES[implementation](execution.program, provider)
    passes.check(dataclasses.replace(execution, program=elaborated), passes.SINGLE_PASSES[name])


def test_every_pass_has_an_example():
    assert EXAMPLES.keys() == passes.observed_passes().keys() - {"symbol_ref_utils"}


@pytest.mark.parametrize("name", EXAMPLES)
def test_example_of_pass(name):
    execution = programs.load_execution(gtir_reference.SUITE.cases[EXAMPLES[name]])
    assert name in passes.check(execution, passes.PIPELINES["passes-gtfn"])

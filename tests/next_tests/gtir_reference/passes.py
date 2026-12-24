# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause
"""The transformations of GTIR, and a check of each of their steps on the reference interpreter."""

from __future__ import annotations

import types
import unittest.mock
from collections.abc import Callable
from typing import Any, Final

import gt4py.next as gtx
from gt4py.next import common
from gt4py.next.iterator import ir
from gt4py.next.iterator.transforms import (
    inline_center_deref_lift_vars,
    pass_manager,
    power_unrolling,
    propagate_deref,
    prune_casts,
)
from gt4py.next.iterator.type_system import inference
from gt4py.next.utils import IDGeneratorPool

from . import data, interpreter, programs, type_checker


Transformation = Callable[[ir.Program, common.OffsetProvider], ir.Program]


class ChangedMeaning(Exception):
    """A pass gives a program that does not compute what the case expects."""


def offset_provider(execution: programs.Execution) -> dict[str, common.NeighborConnectivity]:
    """The connectivities of a case, in the form that passes and backends take."""
    result = {}
    for name, table in execution.tables.items():
        type_ = execution.offsets[name]
        result[name] = gtx.as_connectivity(
            [*type_.domain],
            type_.codomain,
            table,
            skip_value=data.NO_NEIGHBOR if data.NO_NEIGHBOR in table else None,
        )
    return result


# -- Transformations --------------------------------------------------------------------


def _gtfn(program: ir.Program, provider: common.OffsetProvider) -> ir.Program:
    return pass_manager.apply_common_transforms(
        program, offset_provider=provider, extract_temporaries=True, unroll_reduce=True
    )


def _fieldview(program: ir.Program, provider: common.OffsetProvider) -> ir.Program:
    return pass_manager.apply_fieldview_transforms(program, offset_provider=provider)


def _scan_fusion(program: ir.Program, provider: common.OffsetProvider) -> ir.Program:
    from gt4py.next.program_processors.runners.dace.workflow import translation

    return translation._preprocess_program(program, provider, True, "field_operator", None)


#: The sequences of passes that the backends run. The one of `roundtrip` is a part of `gtfn`.
PIPELINES: Final[dict[str, Transformation]] = {
    "passes-gtfn": _gtfn,
    "passes-fieldview": _fieldview,
    "passes-scan-fusion": _scan_fusion,
}


def _prune_casts(program: ir.Program, provider: common.OffsetProvider) -> ir.Program:
    offset_provider_type = common.offset_provider_to_type(provider)
    typed = inference.infer(program, offset_provider_type=offset_provider_type)
    return prune_casts.PruneCasts.apply(typed)


#: Passes that no pipeline runs on a whole program.
SINGLE_PASSES: Final[dict[str, Transformation]] = {
    "InlineCenterDerefLiftVars": lambda program, _: (
        inline_center_deref_lift_vars.InlineCenterDerefLiftVars.apply(
            program, uids=IDGeneratorPool()
        )
    ),
    "PowerUnrolling": lambda program, _: power_unrolling.PowerUnrolling.apply(program),
    "PropagateDeref": lambda program, _: propagate_deref.PropagateDeref.apply(program),
    "PruneCasts": _prune_casts,
}


# -- Steps ------------------------------------------------------------------------------


class _Observed:
    """Stands for a pass, and reports each program that it returns.

    A pass can be a function, a class with a method `apply`, an instance with a method `visit`,
    or a module with one of them.
    """

    def __init__(self, name: str, target: Any, report: Callable[[str, ir.Program], None]) -> None:
        self._name, self._target, self._report = name, target, report

    def __getattr__(self, attribute: str) -> Any:
        value = getattr(self._target, attribute)
        return _Observed(self._name, value, self._report) if callable(value) else value

    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        result = self._target(*args, **kwargs)
        if isinstance(result, ir.Program):
            self._report(self._name, result)
            return result
        if isinstance(self._target, type):
            return _Observed(self._name, result, self._report)
        return result


def observed_passes() -> dict[str, Any]:
    """What `pass_manager` imports from the modules of the passes, by name."""
    package = pass_manager.__name__.rpartition(".")[0]
    found = {}
    for name, value in vars(pass_manager).items():
        module = value.__name__ if isinstance(value, types.ModuleType) else None
        module = module or getattr(value, "__module__", None) or ""
        if module.startswith(f"{package}.") and module != pass_manager.__name__:
            found[name] = value
    return found


def check(execution: programs.Execution, transformation: Transformation) -> list[str]:
    """Run a transformation, and the reference interpreter after each of its passes.

    Returns:
        The names of the passes that changed the program.

    Raises:
        ChangedMeaning: If the program after a pass has another result.
    """
    last = execution.program
    changed: list[str] = []
    elaborated = False

    def report(name: str, program: ir.Program) -> None:
        nonlocal last, elaborated
        elaborated = elaborated or name == "infer_domain"
        if program == last:
            return
        last = program
        changed.append(name)
        try:
            type_checker.check_program(program, execution.offsets)
            results = interpreter.run(
                program,
                execution.offsets,
                execution.tables,
                execution.inputs,
                execution.outputs,
                execution.shared,
                elaborated=elaborated,
            )
            programs.check_results(execution, results)
        except Exception as error:
            raise ChangedMeaning(f"{name}: {type(error).__name__}: {error}\n{program}") from error

    provider = offset_provider(execution)
    observed = {name: _Observed(name, value, report) for name, value in observed_passes().items()}
    with unittest.mock.patch.multiple(pass_manager, **observed):
        result = transformation(execution.program, provider)
    report("the last step", result)
    return changed

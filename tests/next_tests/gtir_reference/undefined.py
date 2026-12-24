# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause
"""The value `⊥` of the semantics of GTIR, and the list of the rules that are implemented."""

from __future__ import annotations

from collections.abc import Callable
from typing import Final, TypeVar


_F = TypeVar("_F", bound=Callable)

#: The rules that a function of the reference interpreter implements.
IMPLEMENTED: Final[set[str]] = set()


def implements(*rules: str) -> Callable[[_F], _F]:
    """Record that a function implements rules of the definition, given by their ids."""

    def decorator(fun: _F) -> _F:
        IMPLEMENTED.update(rules)
        return fun

    return decorator


class Undefined(Exception):
    """The value of an expression is `⊥`.

    An exception models `⊥` because operations are strict: it passes through all of
    them up to the element of a field that is computed.

    Attributes:
        rule: Id of the rule that gives `⊥`.
    """

    def __init__(self, rule: str, message: str) -> None:
        super().__init__(f"{rule}: {message}")
        self.rule = rule

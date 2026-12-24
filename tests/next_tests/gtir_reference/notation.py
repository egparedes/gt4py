# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Text notation of the types and offsets that a case of the GTIR suite declares.

The text form of GTIR has no types of parameters, so a case gives them in its header:

    # params: a: [Vertexₕ, KDimᵥ] f64, n: i32, t: {f64, [Vertexₕ] f64}
    # offsets: V2E: Vertexₕ × V2Eₗ[4] → Edgeₕ
"""

from __future__ import annotations

import re
from typing import Final

from gt4py.next import common
from gt4py.next.iterator import pretty_printer
from gt4py.next.type_system import type_specifications as ts


_KINDS: Final = {suffix: kind for kind, suffix in pretty_printer.AXIS_KIND_SUFFIX.items()}
_DIM: Final = rf"[^\W\d]\w*[{''.join(_KINDS)}]"
_TOKEN_RE: Final = re.compile(rf"\s*({_DIM}|\w+|[\[\]{{}}:,])")
_OFFSET_RE: Final = re.compile(rf"(\w+): ({_DIM}) × ({_DIM})\[(\d+)\] → ({_DIM})")


def dimension(text: str) -> common.Dimension:
    return common.Dimension(text[:-1], kind=_KINDS[text[-1]])


class _TypeParser:
    def __init__(self, text: str) -> None:
        self.tokens = _TOKEN_RE.findall(text)
        if "".join(self.tokens) != re.sub(r"\s", "", text):
            raise ValueError(f"Invalid type notation '{text}'.")
        self.pos = 0

    def peek(self) -> str:
        return self.tokens[self.pos] if self.pos < len(self.tokens) else ""

    def take(self, expected: str | None = None) -> str:
        token = self.peek()
        if not token or (expected is not None and token != expected):
            raise ValueError(f"Expected '{expected or 'a token'}', got '{token}'.")
        self.pos += 1
        return token

    def items(self, close: str) -> list[str]:
        items = []
        while self.peek() != close:
            items.append(self.take())
            if self.peek() != close:
                self.take(",")
        self.take(close)
        return items

    def type_(self) -> ts.DataType:
        if self.peek() == "{":
            self.take()
            types = []
            while self.peek() != "}":
                types.append(self.type_())
                if self.peek() != "}":
                    self.take(",")
            self.take("}")
            return ts.TupleType(types=types)
        if self.peek() == "[":
            self.take()
            dims = [dimension(dim) for dim in self.items("]")]
            dtype = self.type_()
            assert isinstance(dtype, ts.ScalarType)
            return ts.FieldType(dims=dims, dtype=dtype)
        return ts.ScalarType(kind=pretty_printer.SCALAR_TYPE_KINDS[self.take()])


def parse_type(text: str) -> ts.DataType:
    """The type for a notation such as `{[Vertexₕ, KDimᵥ] f64, i32}`."""
    parser = _TypeParser(text)
    type_ = parser.type_()
    if parser.peek():
        raise ValueError(f"Unexpected '{parser.peek()}' after the type in '{text}'.")
    return type_


def parse_params(text: str) -> dict[str, ts.DataType]:
    """The types by name for a notation such as `a: [Vertexₕ] f64, n: i32`."""
    parser = _TypeParser(text)
    params: dict[str, ts.DataType] = {}
    while parser.peek():
        if params:
            parser.take(",")
        name = parser.take()
        parser.take(":")
        params[name] = parser.type_()
    return params


def parse_offsets(text: str) -> dict[str, common.NeighborConnectivityType]:
    """The connectivity types by offset for `V2E: Vertexₕ × V2Eₗ[4] → Edgeₕ, ...`."""
    offsets = {}
    for item in filter(None, text.split(", ")):
        if not (m := _OFFSET_RE.fullmatch(item)):
            raise ValueError(f"Invalid offset notation '{item}'.")
        name, source, local, size, target = m.groups()
        offsets[name] = common.NeighborConnectivityType(
            domain=(dimension(source), dimension(local)),
            codomain=dimension(target),
            skip_value=None,
            dtype=None,
            max_neighbors=int(size),
        )
    return offsets

# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Operator model, tables and generated blocks that only the GT4Py Next language reference has.

`_suite` imports this module in an environment without `gt4py`, so it can only use the
standard library.
"""

from __future__ import annotations

import dataclasses
import re
from collections.abc import Iterator, Mapping
from typing import Any, Final, Literal

from next_tests.reference_suite import Suite, format_tracking, render_table, rule_link


# -- Dtypes ------------------------------------------------------------------------

KINDS: Final = {
    "bool": "bool",
    **{f"int{w}": "int" for w in (8, 16, 32, 64)},
    **{f"uint{w}": "uint" for w in (8, 16, 32, 64)},
    **{f"float{w}": "float" for w in (32, 64)},
}
BITS: Final = {dt: (1 if dt == "bool" else int(re.sub(r"\D", "", dt))) for dt in KINDS}


# -- Operator model ---------------------------------------------------------------

Verdict = tuple[Literal["accept", "reject"], str | None]
REJECT: Final[Verdict] = ("reject", None)


def operator_entry(tables: Mapping[str, Any], symbol: str, arity: int) -> dict[str, Any]:
    (entry,) = (o for o in tables["operator"] if o["symbol"] == symbol and o["arity"] == arity)
    return entry


def operator_rule(entry: Mapping[str, Any], dtype: str) -> str:
    rule = entry["rule"]
    return rule if isinstance(rule, str) else rule.get(KINDS[dtype], next(iter(rule.values())))


def _promote_array_api(tables: Mapping[str, Any], a: str, b: str) -> str | None:
    if a == b:
        return a
    ka, kb = KINDS[a], KINDS[b]
    if ka == kb and ka != "bool":
        return a if BITS[a] >= BITS[b] else b
    for x, y, result in tables["promotion"]["mixed_sign"]:
        if {a, b} == {x, y}:
            return result
    return None


def _result(entry: Mapping[str, Any], dtype: str, at_main: bool) -> str:
    result = entry.get("at_main", {}).get("result", entry["result"]) if at_main else entry["result"]
    if isinstance(result, dict):
        result = result[KINDS[dtype]]
    return dtype if result == "operand" else result


def apply_operator(
    tables: Mapping[str, Any], symbol: str, a: str, b: str | None, *, at_main: bool = False
) -> Verdict:
    """Verdict and result dtype of `a <symbol> b` (or `<symbol> a`) on scalar operands."""
    entry = operator_entry(tables, symbol, 1 if b is None else 2)
    kinds = entry["kinds"]
    if b is None:
        return ("accept", _result(entry, a, at_main)) if KINDS[a] in kinds else REJECT
    promotion = entry.get("promotion")
    if at_main:
        promotion = entry.get("at_main", {}).get("promotion", promotion)
    if KINDS[a] not in kinds or KINDS[b] not in kinds:
        return REJECT
    if a == b:
        dtype: str | None = a
    elif promotion == "array-api":
        dtype = _promote_array_api(tables, a, b)
    elif promotion == "base":
        dtype = a
    else:
        dtype = None
    return REJECT if dtype is None else ("accept", _result(entry, dtype, at_main))


def literal_dtype_at_main(literal: str) -> str:
    if literal in ("True", "False"):
        return "bool"
    if "." in literal:
        return "float64"
    return "int32" if -(2**31) <= int(literal) < 2**31 else "int64"


def literal_fits(tables: Mapping[str, Any], literal: str, dtype: str) -> bool:
    """Whether a literal can take `dtype` from its context (rules `lit-*`)."""
    kind = KINDS[dtype]
    if literal in ("True", "False"):
        return kind == "bool"
    if "." in literal:
        return kind == "float"
    n = int(literal)
    if kind == "float":
        return abs(n) <= tables["meta"]["float_exact_bound"][dtype]
    if kind == "int":
        return -(2 ** (BITS[dtype] - 1)) <= n < 2 ** (BITS[dtype] - 1)
    if kind == "uint":
        return 0 <= n < 2 ** BITS[dtype]
    return False


def apply_literal(
    tables: Mapping[str, Any],
    symbol: str,
    dtype: str,
    literal: str,
    *,
    literal_left: bool = False,
    at_main: bool = False,
) -> Verdict:
    """Verdict and result dtype of `x <symbol> <literal>` with `x` of type `dtype`."""
    if at_main:
        lit = literal_dtype_at_main(literal)
    elif literal_fits(tables, literal, dtype):
        lit = dtype
    else:
        return REJECT
    a, b = (lit, dtype) if literal_left else (dtype, lit)
    return apply_operator(tables, symbol, a, b, at_main=at_main)


@dataclasses.dataclass(frozen=True)
class TableRow:
    """One operator application of the operator tables."""

    id: str
    source: str  # the body of the definition: an expression over `x` and `y`
    params: tuple[str, ...]  # the dtypes of `x` (and `y`)
    rule: str
    reference: Verdict
    at_main: Verdict
    tracking: str | None


def table_rows(tables: Mapping[str, Any]) -> Iterator[TableRow]:
    """All rows of the scalar operator tables, with the reference and the `main` verdicts."""
    rules = {rule["id"]: rule for rule in tables["rule"]}
    dtypes = tables["meta"]["dtypes"]
    literals = [*tables["meta"]["int_literals"], *tables["meta"]["other_literals"]]

    def row(
        row_id: str, source: str, params: tuple[str, ...], rule: str, ref: Verdict, main: Verdict
    ) -> TableRow:
        tracking = None
        if ref != main:
            # Literal rows differ through literal typing, which the other proposed
            # operator rules (`**`) depend on; the other rows through their own rule.
            owner = "lit-context" if row_id.startswith("lit") else rule
            tracking = rules[owner].get("tracking")
            if not tracking:
                raise ValueError(
                    f"Row '{row_id}' differs at 'main', but '{owner}' is not proposed."
                )
        return TableRow(row_id, source, params, rule, ref, main, tracking)

    for entry in tables["operator"]:
        symbol, arity = entry["symbol"], entry["arity"]
        if arity == 1:
            for a in dtypes:
                src = f"{symbol} x" if symbol == "not" else f"{symbol}x"
                yield row(
                    f"unary[{symbol}]-{a}", src, (a,), operator_rule(entry, a),
                    apply_operator(tables, symbol, a, None),
                    apply_operator(tables, symbol, a, None, at_main=True),
                )  # fmt: skip
            continue
        for a in dtypes:
            for b in dtypes:
                yield row(
                    f"binary[{symbol}]-{a}-{b}", f"x {symbol} y", (a, b), operator_rule(entry, a),
                    apply_operator(tables, symbol, a, b),
                    apply_operator(tables, symbol, a, b, at_main=True),
                )  # fmt: skip
        for a in dtypes:
            for lit in literals:
                sides = [False, True] if symbol == "**" else [False]
                for left in sides:
                    src = f"{lit} {symbol} x" if left else f"x {symbol} {lit}"
                    name = f"lit[{symbol}]-{lit}-{a}" if left else f"lit[{symbol}]-{a}-{lit}"
                    yield row(
                        name, src, (a,), operator_rule(entry, a),
                        apply_literal(tables, symbol, a, lit, literal_left=left),
                        apply_literal(tables, symbol, a, lit, literal_left=left, at_main=True),
                    )  # fmt: skip


# -- Generated blocks of the pages ------------------------------------------------


def _kinds_text(kinds: list[str]) -> str:
    names = {
        "bool": "`bool`",
        "int": "signed integer",
        "uint": "unsigned integer",
        "float": "floating-point",
    }
    return ", ".join(names[k] for k in kinds) if kinds else "none"


def _code(text: str) -> str:
    return f"`{text}`"


def _result_text(result: Any) -> str:
    if result == "operand":
        return "the operand dtype"
    if isinstance(result, dict):
        parts = []
        for kind, value in result.items():
            parts.append(
                f"{_kinds_text([kind])}: "
                + ("the operand dtype" if value == "operand" else f"`{value}`")
            )
        return "; ".join(parts)
    return f"`{result}`"


def _render_operators(suite: Suite) -> str:
    rows = []
    for entry in suite.tables["operator"]:
        symbol = entry["symbol"]
        operator = (
            _code(f"{symbol} a" if symbol == "not" else f"{symbol}a")
            if entry["arity"] == 1
            else _code(f"a {symbol} b")
        )
        rules = sorted(
            {entry["rule"]} if isinstance(entry["rule"], str) else set(entry["rule"].values())
        )
        at_main = ""
        if "at_main" in entry:
            at_main = {
                "result": "the operand dtype for every kind",
                "promotion": "any two non-`bool` dtypes; the result has the left operand's dtype",
            }[next(iter(entry["at_main"]))]
        rows.append(
            [
                operator,
                _kinds_text(entry["kinds"]),
                _result_text(entry["result"]),
                ", ".join(rule_link(suite, rule) for rule in rules),
                at_main,
            ]
        )
    return render_table(
        ["Operator", "Operand dtypes", "Result", "Rule", "At `main`, where different"], rows
    )


def _render_promotion(tables: Mapping[str, Any]) -> str:
    rows = [[f"`{a}`", f"`{b}`", f"`{r}`"] for a, b, r in tables["promotion"]["mixed_sign"]]
    return render_table(["Signed", "Unsigned", "Result"], rows)


def _render_dtypes(tables: Mapping[str, Any]) -> str:
    aliases = {"bool": "`bool`", "int64": "`int`", "float64": "`float`"}
    rows = [
        [
            f"`{dt}`",
            _kinds_text([KINDS[dt]]),
            str(BITS[dt]) if dt != "bool" else "",
            aliases.get(dt, ""),
        ]
        for dt in tables["meta"]["dtypes"]
    ]
    return render_table(["Dtype", "Kind", "Bits", "Python annotation"], rows)


def _render_literals(tables: Mapping[str, Any]) -> str:
    dtypes = tables["meta"]["dtypes"]
    literals = [*tables["meta"]["int_literals"], *tables["meta"]["other_literals"]]
    rows = [
        [
            f"`{lit}`",
            f"`{literal_dtype_at_main(lit)}`",
            ", ".join(f"`{dt}`" for dt in dtypes if literal_fits(tables, lit, dt)),
        ]
        for lit in literals
    ]
    return render_table(["Literal", "Dtype at `main`", "Dtypes it can take (reference)"], rows)


def _render_excluded(tables: Mapping[str, Any]) -> str:
    at_main_text = {
        "hint": "rejected, with a hint",
        "rejected": "rejected",
        "crash": "crash",
        "accepted": "accepted",
    }
    rows = []
    for e in tables["excluded"]:
        at_main = at_main_text[e["at_main"]]
        if e.get("tracking"):
            at_main += f" ({format_tracking(e['tracking'])})"
        disposition = e["disposition"] + ("; pending decision" if e.get("pending") else "")
        rows.append(
            [
                e["construct"],
                f"`ast.{e['node']}`",
                disposition,
                at_main,
                f"`{e['case']}`" if e.get("case") else "",
            ]
        )
    return render_table(["Construct", "Node", "Disposition", "At `main`", "Case"], rows)


def render_blocks(suite: Suite) -> dict[str, str]:
    """The generated blocks that only this suite has, by block name."""
    tables = suite.tables
    return {
        "operators": _render_operators(suite),
        "promotion": _render_promotion(tables),
        "dtypes": _render_dtypes(tables),
        "literals": _render_literals(tables),
        "excluded": _render_excluded(tables),
    }

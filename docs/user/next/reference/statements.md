# Statements

This chapter defines the statements of a definition's body: assignments and
declarations, `if`, `return`, and statements without effect.

<!-- generated: rules-statements -->

| Rule                                                  | Statement                                                                                                              | Status                                                   |
| ----------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------- |
| {ref}`stmt-assign <rule-stmt-assign>`                 | An assignment target is a name or a tuple of names; an undeclared name takes the type of each binding                  | implemented                                              |
| {ref}`stmt-assign-chained <rule-stmt-assign-chained>` | `a = b = e` binds every target to the value of `e`                                                                     | proposed (issue draft `07-chained-assignment-assertion`) |
| {ref}`stmt-declare <rule-stmt-declare>`               | `x: T = e` requires `e` to have type `T`                                                                               | implemented                                              |
| {ref}`stmt-declare-bare <rule-stmt-declare-bare>`     | `x: T` declares `x`, which is read only where it is assigned on every path                                             | proposed (issue draft `16-declarations`)                 |
| {ref}`stmt-declared-type <rule-stmt-declared-type>`   | A declared name keeps its declared type                                                                                | proposed (issue draft `16-declarations`)                 |
| {ref}`stmt-unpack <rule-stmt-unpack>`                 | Tuple unpacking binds one name per element; one starred name takes the rest as a tuple                                 | implemented                                              |
| {ref}`stmt-if <rule-stmt-if>`                         | An `if` statement has a scalar `bool` test; names bound after it have one type                                         | implemented                                              |
| {ref}`stmt-return <rule-stmt-return>`                 | Every path ends in a `return` of a value, and all returns have one type                                                | implemented                                              |
| {ref}`stmt-reachable <rule-stmt-reachable>`           | No statement follows a `return` on the same path                                                                       | proposed (issue draft `19-unreachable-statements`)       |
| {ref}`stmt-no-effect <rule-stmt-no-effect>`           | `pass` and string statements are valid anywhere in a body and have no effect; other expression statements are rejected | implemented                                              |

<!-- end generated: rules-statements -->

(rule-stmt-assign)=

## `stmt-assign`: assignment

`x = e` binds the name `x` to the value of `e`. A name can be bound again
later. A name that is not declared ({ref}`rule-stmt-declare`) takes the type of
each binding, so it can be bound to values of different types. The target of
an assignment, with or without an annotation, is a name, or a tuple of names
({ref}`rule-stmt-unpack`). An attribute, a subscript or a list is not a
target, alone or as an element of a tuple. A definition does not change a
value, so `p.x = e` and `t[0] = e` are rejected, even where Python would
change the argument, as for a dataclass that is not frozen; `[a, b] = t` is
written `a, b = t`. A nested tuple is not a target either (the catalogue of excluded constructs).

```{literalinclude} ../../../../tests/next_tests/reference_cases/statements/assign_rebind.py
:start-at: import
:caption: Accepted: rebinding at another type (`statements/assign_rebind`)
```

```{literalinclude} ../../../../tests/next_tests/reference_cases/statements/assign_attribute_target.py
:start-at: import
:caption: Rejected: a field of a named collection as a target (`statements/assign_attribute_target`)
```

**Known defect.** An attribute or a subscript as an element of a tuple target,
`a, p.x = t`, crashes the frontend instead of being rejected
(`statements/unpack_attribute_target`, issue draft 27).

(rule-stmt-assign-chained)=

## `stmt-assign-chained`: chained assignment

`a = b = e` binds both `a` and `b` to the value of `e`.

**Proposed.** GT4Py crashes on chained assignments today (issue draft 07).

(rule-stmt-declare)=

## `stmt-declare`: declaration with a value

`x: T = e` declares the name `x` with type `T`, and binds it to the value of
`e`, which has type `T`. A Python number has no type: Python ignores the
annotation, so `x: float64 = 1.0` is rejected, and `x: float64 = float64(1.0)`
or `x = 1.0` is written instead ({ref}`rule-lit-no-dtype`). The same holds for
binding a Python number to a name declared without a value.

```{literalinclude} ../../../../tests/next_tests/reference_cases/statements/declare_mismatch.py
:start-at: import
:caption: Rejected: the value is not of the declared type (`statements/declare_mismatch`)
```

(rule-stmt-declare-bare)=

## `stmt-declare-bare`: declaration without a value

`x: T` declares the name `x` with type `T`, without binding it. A declared name
is read only where it is bound on every path that reaches the read.

**Proposed.** GT4Py rejects declarations without a value today (issue
draft 16).

```{literalinclude} ../../../../tests/next_tests/reference_cases/statements/bare_declaration.py
---
start-at: import
caption: Accepted, proposed (`statements/bare_declaration`)
---
```

(rule-stmt-declared-type)=

## `stmt-declared-type`: declared names keep their type

A declared name keeps its declared type. Binding it to a value of another type
is rejected, and so is declaring it again with another type. Declaring it
again with the same type is valid, and so is declaring a parameter with its
own type.

**Proposed.** GT4Py accepts both rejected forms today (issue draft 16).

```{literalinclude} ../../../../tests/next_tests/reference_cases/statements/declared_rebind_other_type.py
---
start-at: import
caption: Rejected, proposed (`statements/declared_rebind_other_type`)
---
```

(rule-stmt-unpack)=

## `stmt-unpack`: tuple unpacking

`a, b = t` binds one name per element of the tuple `t`; the number of names
equals the length of `t`. One name may be starred, as in `a, *b = t`: it is
bound to a tuple of the elements that the other names do not take.

```{literalinclude} ../../../../tests/next_tests/reference_cases/statements/unpack_starred.py
:start-at: import
:caption: Accepted: a starred name (`statements/unpack_starred`)
```

(rule-stmt-if)=

## `stmt-if`: `if` statements

The test of an `if` statement is a scalar `bool`; there is no `if` over field
values. Only the selected branch is executed
({ref}`rule-num-selected-branch`). After the statement, a name is bound if it
is bound on every path through it, and it has the same type on all of them. A
name bound to a Python number on one path and to a typed value on another is
rejected ({ref}`rule-lit-no-dtype`).

```{literalinclude} ../../../../tests/next_tests/reference_cases/statements/if_bound_in_both_branches.py
---
start-at: import
caption: Accepted (`statements/if_bound_in_both_branches`)
---
```

```{literalinclude} ../../../../tests/next_tests/reference_cases/statements/if_branch_types.py
:start-at: import
:caption: Rejected: the branches bind `y` to different types (`statements/if_branch_types`)
```

(rule-stmt-return)=

## `stmt-return`: `return`

Every path through the body ends in a `return` of a value, and all of them
return values of one type, the return type of the definition. A returned
value is not a Python number ({ref}`rule-lit-no-dtype`).

**Known defect.** A body with a path that does not return crashes the frontend
with an `AssertionError` instead of being rejected (issue draft 03).

(rule-stmt-reachable)=

## `stmt-reachable`: unreachable statements

No statement follows a `return` on the same path.

**Proposed.** GT4Py accepts statements after a `return` today, and drops them
(issue draft 19).

(rule-stmt-no-effect)=

## `stmt-no-effect`: statements without effect

`pass` and a statement that is a string literal are valid anywhere in a body,
and have no effect. A string statement at the start of the body is the
docstring.

Any other expression statement, such as `x + x` or a call, is rejected in a
field operator or a scan operator: these definitions have no side effects,
so the statement could only be a mistake. In a program, a call statement such
as `fop(x, out=y)` is the form of a statement.

```{literalinclude} ../../../../tests/next_tests/reference_cases/statements/expression_statement_call.py
:start-at: import
:caption: Rejected: a call as a statement (`statements/expression_statement_call`)
```

**Known defect.** A string statement inside a branch, and any other expression
statement, crash the frontend instead of being accepted or rejected (issue
draft 04).

# Definition of GTIR

GTIR is the intermediate representation between the frontend and the backends of `gt4py.next`. These pages define which programs are valid and what a valid program computes. They describe the language, not a particular implementation of it: the classes in `iterator/ir.py` are its abstract syntax, and the parser, the type inference, the passes and the backends are implementations that can conform or not.

[ADR XXXG](../../ADRs/next/XXXG-GTIR_Definition.md) records why the definition exists and how it settles the cases on which implementations disagree.

## Pages

- [Syntax](syntax.md): the abstract grammar, the text form and the scope of names.
- [Types](types.md): which programs are well typed, and the type of each expression.

The semantics is not written yet.

## Rules and cases

Every rule has an id, which is a link target, and cases that show it. A case is a file in `tests/next_tests/gtir_reference/<chapter>`, with a header and GTIR text:

```text
# rule: gtir-syn-precedence
# expect: accept
# same: lift(f(x))

↑f(x)
```

A case of the types chapter also declares the types of its parameters (`params`) and connectivities (`offsets`). If it has a `type`, it is a single expression of that type, and the suite makes a program of it.

`expect` is the verdict on the program:

- `accept`: the program is valid;
- `reject`: the program is invalid;
- `undefined`: the program is valid, but nothing is required of its result.

An implementation that fails on a case has an entry in `deviations.toml`, with a reference to the defect and the way in which it fails. The test of that case is a strict expected failure, so the entry has to be removed when the defect is fixed.

The rule tables of these pages are generated from `tables.toml`. After a change of it, run:

```bash
./scripts/run reference-suite generate
```

A row marked "pending decision" states the choice that the cases assume until the question named in `tables.toml` is answered.

## All rules

<!-- generated: rules-all -->

| Rule                                                                     | Chapter                  |
| ------------------------------------------------------------------------ | ------------------------ |
| [gtir-syn-tokens](syntax.md#rule-gtir-syn-tokens)                        | syntax                   |
| [gtir-syn-literal](syntax.md#rule-gtir-syn-literal)                      | syntax                   |
| [gtir-syn-literal-typed](syntax.md#rule-gtir-syn-literal-typed)          | syntax; pending decision |
| [gtir-syn-infinity](syntax.md#rule-gtir-syn-infinity)                    | syntax                   |
| [gtir-syn-dimension](syntax.md#rule-gtir-syn-dimension)                  | syntax                   |
| [gtir-syn-offset](syntax.md#rule-gtir-syn-offset)                        | syntax                   |
| [gtir-syn-call](syntax.md#rule-gtir-syn-call)                            | syntax                   |
| [gtir-syn-lambda](syntax.md#rule-gtir-syn-lambda)                        | syntax                   |
| [gtir-syn-operator](syntax.md#rule-gtir-syn-operator)                    | syntax                   |
| [gtir-syn-precedence](syntax.md#rule-gtir-syn-precedence)                | syntax                   |
| [gtir-syn-if](syntax.md#rule-gtir-syn-if)                                | syntax                   |
| [gtir-syn-bracket](syntax.md#rule-gtir-syn-bracket)                      | syntax                   |
| [gtir-syn-program](syntax.md#rule-gtir-syn-program)                      | syntax                   |
| [gtir-syn-function](syntax.md#rule-gtir-syn-function)                    | syntax                   |
| [gtir-syn-temporary](syntax.md#rule-gtir-syn-temporary)                  | syntax                   |
| [gtir-syn-set-at](syntax.md#rule-gtir-syn-set-at)                        | syntax                   |
| [gtir-syn-if-stmt](syntax.md#rule-gtir-syn-if-stmt)                      | syntax                   |
| [gtir-syn-scope](syntax.md#rule-gtir-syn-scope)                          | syntax                   |
| [gtir-syn-unique](syntax.md#rule-gtir-syn-unique)                        | syntax; pending decision |
| [gtir-type-param](types.md#rule-gtir-type-param)                         | types                    |
| [gtir-type-dims](types.md#rule-gtir-type-dims)                           | types                    |
| [gtir-type-function](types.md#rule-gtir-type-function)                   | types                    |
| [gtir-type-call](types.md#rule-gtir-type-call)                           | types                    |
| [gtir-type-temporary](types.md#rule-gtir-type-temporary)                 | types                    |
| [gtir-type-set-at](types.md#rule-gtir-type-set-at)                       | types                    |
| [gtir-type-if-stmt](types.md#rule-gtir-type-if-stmt)                     | types                    |
| [gtir-type-arith](types.md#rule-gtir-type-arith)                         | types                    |
| [gtir-type-math](types.md#rule-gtir-type-math)                           | types                    |
| [gtir-type-power](types.md#rule-gtir-type-power)                         | types                    |
| [gtir-type-compare](types.md#rule-gtir-type-compare)                     | types                    |
| [gtir-type-logic](types.md#rule-gtir-type-logic)                         | types                    |
| [gtir-type-cast](types.md#rule-gtir-type-cast)                           | types                    |
| [gtir-type-if](types.md#rule-gtir-type-if)                               | types                    |
| [gtir-type-tuple](types.md#rule-gtir-type-tuple)                         | types                    |
| [gtir-type-tuple-get](types.md#rule-gtir-type-tuple-get)                 | types                    |
| [gtir-type-map-tuple](types.md#rule-gtir-type-map-tuple)                 | types                    |
| [gtir-type-range](types.md#rule-gtir-type-range)                         | types                    |
| [gtir-type-domain](types.md#rule-gtir-type-domain)                       | types                    |
| [gtir-type-domain-set](types.md#rule-gtir-type-domain-set)               | types                    |
| [gtir-type-domain-range](types.md#rule-gtir-type-domain-range)           | types                    |
| [gtir-type-offset](types.md#rule-gtir-type-offset)                       | types                    |
| [gtir-type-shift](types.md#rule-gtir-type-shift)                         | types                    |
| [gtir-type-deref](types.md#rule-gtir-type-deref)                         | types                    |
| [gtir-type-can-deref](types.md#rule-gtir-type-can-deref)                 | types                    |
| [gtir-type-lift](types.md#rule-gtir-type-lift)                           | types                    |
| [gtir-type-neighbors](types.md#rule-gtir-type-neighbors)                 | types                    |
| [gtir-type-list](types.md#rule-gtir-type-list)                           | types                    |
| [gtir-type-map-list](types.md#rule-gtir-type-map-list)                   | types                    |
| [gtir-type-reduce](types.md#rule-gtir-type-reduce)                       | types                    |
| [gtir-type-as-fieldop](types.md#rule-gtir-type-as-fieldop)               | types                    |
| [gtir-type-as-fieldop-domain](types.md#rule-gtir-type-as-fieldop-domain) | types                    |
| [gtir-type-scan](types.md#rule-gtir-type-scan)                           | types                    |
| [gtir-type-broadcast](types.md#rule-gtir-type-broadcast)                 | types                    |
| [gtir-type-index](types.md#rule-gtir-type-index)                         | types                    |
| [gtir-type-concat-where](types.md#rule-gtir-type-concat-where)           | types                    |

<!-- end generated: rules-all -->

# Definition of GTIR

GTIR is the intermediate representation between the frontend and the backends of `gt4py.next`. These pages define which programs are valid and what a valid program computes. They describe the language, not a particular implementation of it: the classes in `iterator/ir.py` are its abstract syntax, and the parser, the type inference, the passes and the backends are implementations that can conform or not.

[ADR XXXG](../../ADRs/next/XXXG-GTIR_Definition.md) records why the definition exists and how it settles the cases on which implementations disagree.

## Pages

- [Syntax](syntax.md): the abstract grammar, the text form and the scope of names.

Typing and semantics are not written yet.

## Rules and cases

Every rule has an id, which is a link target, and cases that show it. A case is a file in `tests/next_tests/gtir_reference/<chapter>`, with a header and GTIR text:

```text
# rule: gtir-syn-precedence
# expect: accept
# same: lift(f(x))

↑f(x)
```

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

| Rule                                                            | Chapter                  |
| --------------------------------------------------------------- | ------------------------ |
| [gtir-syn-tokens](syntax.md#rule-gtir-syn-tokens)               | syntax                   |
| [gtir-syn-literal](syntax.md#rule-gtir-syn-literal)             | syntax                   |
| [gtir-syn-literal-typed](syntax.md#rule-gtir-syn-literal-typed) | syntax; pending decision |
| [gtir-syn-infinity](syntax.md#rule-gtir-syn-infinity)           | syntax                   |
| [gtir-syn-dimension](syntax.md#rule-gtir-syn-dimension)         | syntax                   |
| [gtir-syn-offset](syntax.md#rule-gtir-syn-offset)               | syntax                   |
| [gtir-syn-call](syntax.md#rule-gtir-syn-call)                   | syntax                   |
| [gtir-syn-lambda](syntax.md#rule-gtir-syn-lambda)               | syntax                   |
| [gtir-syn-operator](syntax.md#rule-gtir-syn-operator)           | syntax                   |
| [gtir-syn-precedence](syntax.md#rule-gtir-syn-precedence)       | syntax                   |
| [gtir-syn-if](syntax.md#rule-gtir-syn-if)                       | syntax                   |
| [gtir-syn-bracket](syntax.md#rule-gtir-syn-bracket)             | syntax                   |
| [gtir-syn-program](syntax.md#rule-gtir-syn-program)             | syntax                   |
| [gtir-syn-function](syntax.md#rule-gtir-syn-function)           | syntax                   |
| [gtir-syn-temporary](syntax.md#rule-gtir-syn-temporary)         | syntax                   |
| [gtir-syn-set-at](syntax.md#rule-gtir-syn-set-at)               | syntax                   |
| [gtir-syn-if-stmt](syntax.md#rule-gtir-syn-if-stmt)             | syntax                   |
| [gtir-syn-scope](syntax.md#rule-gtir-syn-scope)                 | syntax                   |
| [gtir-syn-unique](syntax.md#rule-gtir-syn-unique)               | syntax; pending decision |

<!-- end generated: rules-all -->

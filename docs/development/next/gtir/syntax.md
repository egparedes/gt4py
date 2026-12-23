# Syntax

GTIR has an abstract syntax, the nodes of `iterator/ir.py`, and a text form, which `pretty_parser.py` reads and `pretty_printer.py` writes. The abstract syntax is normative. The text form is used in the cases and in debug output, and cannot express everything: it has no types of parameters.

## Abstract grammar

A star stands for any number of elements, a question mark for an optional one.

```text
program   P ::= Program(id, F*, x*, T*, S*)              functions, parameters, temporaries, statements
function  F ::= FunctionDefinition(id, x*, e)
temporary T ::= Temporary(id, e?, dtype?)
statement S ::= SetAt(e, e, e)                           expression, domain, target
              | IfStmt(e, S*, S*)
expression e ::= x                                       SymRef
              | v : τ                                    Literal of a scalar type
              | ∞ | -∞                                   InfinityLiteral
              | o                                        OffsetLiteral
              | A                                        AxisLiteral: a dimension name and its kind
              | A → B                                    CartesianOffset
              | λ(x*) → e                                Lambda
              | e(e*)                                    FunCall
name      x                                              Sym where it is declared, SymRef where it is used
```

Everything else is a call of a builtin. A builtin is a name that is declared outside the program.

The node classes also allow a temporary without a domain or a dtype. Such a node is only an intermediate state of a pass and not part of the language.

## Rules

<!-- generated: rules-syntax -->

| Rule                                                            | Statement                                                                               |
| --------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| [gtir-syn-tokens](syntax.md#rule-gtir-syn-tokens)               | Names are ASCII identifiers; there are no comments                                      |
| [gtir-syn-literal](syntax.md#rule-gtir-syn-literal)             | A number without a type has a default type                                              |
| [gtir-syn-literal-typed](syntax.md#rule-gtir-syn-literal-typed) | `value:type` gives a literal its type, which has to contain the value; pending decision |
| [gtir-syn-infinity](syntax.md#rule-gtir-syn-infinity)           | `∞` and `-∞` stand for unbounded ends of a range                                        |
| [gtir-syn-dimension](syntax.md#rule-gtir-syn-dimension)         | A dimension is a name with a mark for its kind                                          |
| [gtir-syn-offset](syntax.md#rule-gtir-syn-offset)               | An offset is a name with the mark `ₒ`, or a pair of dimensions                          |
| [gtir-syn-call](syntax.md#rule-gtir-syn-call)                   | `f(x, y)` calls an expression                                                           |
| [gtir-syn-lambda](syntax.md#rule-gtir-syn-lambda)               | `λ(x) → e` is a function                                                                |
| [gtir-syn-operator](syntax.md#rule-gtir-syn-operator)           | Operators are short forms of calls of builtins                                          |
| [gtir-syn-precedence](syntax.md#rule-gtir-syn-precedence)       | The precedence table fixes how operators nest                                           |
| [gtir-syn-if](syntax.md#rule-gtir-syn-if)                       | `if c then a else b` calls `if_`                                                        |
| [gtir-syn-bracket](syntax.md#rule-gtir-syn-bracket)             | Tuples, shifts, domains and ranges have bracket forms                                   |
| [gtir-syn-program](syntax.md#rule-gtir-syn-program)             | A program has parameters, functions, temporaries and statements, in this order          |
| [gtir-syn-function](syntax.md#rule-gtir-syn-function)           | A function definition names a function                                                  |
| [gtir-syn-temporary](syntax.md#rule-gtir-syn-temporary)         | A temporary has a domain and a dtype                                                    |
| [gtir-syn-set-at](syntax.md#rule-gtir-syn-set-at)               | `t @ D ← e;` assigns an expression to a target on a domain                              |
| [gtir-syn-if-stmt](syntax.md#rule-gtir-syn-if-stmt)             | A conditional statement has two branches, which can be empty                            |
| [gtir-syn-scope](syntax.md#rule-gtir-syn-scope)                 | Every name refers to a declaration that is visible                                      |
| [gtir-syn-unique](syntax.md#rule-gtir-syn-unique)               | A scope does not declare a name twice; pending decision                                 |

<!-- end generated: rules-syntax -->

## Names and literals

<a id="rule-gtir-syn-tokens"></a>

**gtir-syn-tokens.** A name consists of ASCII letters, digits and underscores, and does not start with a digit. Whitespace separates tokens and has no other meaning. The text form has no comments. The words `if`, `then` and `else` are not reserved.

<a id="rule-gtir-syn-literal"></a>

**gtir-syn-literal.** `True` and `False` have the type `bool`. A number with a decimal point or an exponent has the type `float64`. Another number has the type `int32` if it is in the range of it, and otherwise `int64`; it is invalid if it is out of the range of `int64` too. A sign directly before the digits belongs to the number, except after an operand: `a -1` is a subtraction.

<a id="rule-gtir-syn-literal-typed"></a>

**gtir-syn-literal-typed.** `value:type` is a literal of the given type, for example `1:i64`. The type has to contain the value: `300:i8` and `1.5:i32` are invalid. A floating-point type contains every number, rounded to the nearest value of the type. The text form has its own names for the scalar types:

<!-- generated: scalars -->

| Type builtin | Name in the text form |
| ------------ | --------------------- |
| `bool`       | `i1`                  |
| `int8`       | `i8`                  |
| `int16`      | `i16`                 |
| `int32`      | `i32`                 |
| `int64`      | `i64`                 |
| `uint8`      | `u8`                  |
| `uint16`     | `u16`                 |
| `uint32`     | `u32`                 |
| `uint64`     | `u64`                 |
| `float32`    | `f32`                 |
| `float64`    | `f64`                 |

<!-- end generated: scalars -->

<a id="rule-gtir-syn-infinity"></a>

**gtir-syn-infinity.** `∞` and `-∞` are the ends of a range without a bound.

<a id="rule-gtir-syn-dimension"></a>

**gtir-syn-dimension.** A dimension is written as its name with a mark for its kind: `ₕ` for horizontal, `ᵥ` for vertical and `ₗ` for local. The name is a Python identifier, so it can contain letters that are not ASCII.

<a id="rule-gtir-syn-offset"></a>

**gtir-syn-offset.** A name with the mark `ₒ`, such as `V2Eₒ`, is an offset that the offset provider defines. `A → B` with two dimensions is a Cartesian offset from `A` to `B`; most often both are the same dimension.

## Expressions

<a id="rule-gtir-syn-call"></a>

**gtir-syn-call.** `f(x, y)` calls the expression `f`. The function can be any expression that is a name, a call or in parentheses, so `f(x)(y)` calls the result of `f(x)`. A comma can follow the last argument.

<a id="rule-gtir-syn-lambda"></a>

**gtir-syn-lambda.** `λ(x, y) → e` is a function. Its body extends as far to the right as possible. A `let` is a call of a lambda: `(λ(x) → e)(v)` binds `x` to `v` in `e`.

<a id="rule-gtir-syn-operator"></a>

**gtir-syn-operator.** An operator is a short form of a call of a builtin, and stands for the same node:

<!-- generated: operators -->

| Precedence | Form     | Call                  |
| ---------- | -------- | --------------------- |
| 2          | `a ∨ b`  | `or_(a, b)`           |
| 3          | `a ∧ b`  | `and_(a, b)`          |
| 4          | `a == b` | `eq(a, b)`            |
| 4          | `a < b`  | `less(a, b)`          |
| 4          | `a <= b` | `less_equal(a, b)`    |
| 4          | `a > b`  | `greater(a, b)`       |
| 4          | `a >= b` | `greater_equal(a, b)` |
| 5          | `a + b`  | `plus(a, b)`          |
| 5          | `a - b`  | `minus(a, b)`         |
| 6          | `a × b`  | `multiplies(a, b)`    |
| 6          | `a / b`  | `divides(a, b)`       |
| 7          | `·a`     | `deref(a)`            |
| 7          | `¬a`     | `not_(a)`             |
| 7          | `↑a`     | `lift(a)`             |
| 7          | `⇑a`     | `as_fieldop(a)`       |

<!-- end generated: operators -->

Other builtins, such as `not_eq`, `mod`, `floordiv` and `neg`, have no operator.

<a id="rule-gtir-syn-precedence"></a>

**gtir-syn-precedence.** An operator with a higher precedence binds tighter. Binary operators of the same precedence associate to the left, comparisons included: `a < b < c` is `less(less(a, b), c)`. Calls and `[ ]` bind tighter than all operators, so `↑f(x)` is `lift(f(x))`, and applying a lifted function needs parentheses: `(↑f)(x)`.

<a id="rule-gtir-syn-if"></a>

**gtir-syn-if.** `if c then a else b` is `if_(c, a, b)`. It has a lower precedence than all operators, so the `else` branch extends to the right: `if c then a else b + 1` adds 1 only in the `else` branch. A lambda in one of its parts needs parentheses.

<a id="rule-gtir-syn-bracket"></a>

**gtir-syn-bracket.** These forms stand for calls of builtins:

| Form             | Call                                                         |
| ---------------- | ------------------------------------------------------------ |
| `{a, b}`         | `make_tuple(a, b)`                                           |
| `t[i]`           | `tuple_get(i, t)`                                            |
| `⟪o, i, p, j⟫`   | `shift(o, i, p, j)`                                          |
| `A: [a, b[`      | `named_range(A, a, b)`; the end `b` is not part of the range |
| `c⟨ A: [a, b[ ⟩` | `cartesian_domain(named_range(A, a, b))`                     |
| `u⟨ A: [a, b[ ⟩` | `unstructured_domain(named_range(A, a, b))`                  |

## Programs

<a id="rule-gtir-syn-program"></a>

**gtir-syn-program.** The text of a program lists its parameters, and then function definitions, temporaries and statements, in this order:

```text
name(parameters) {
  function = λ(x) → e;
  temporary = temporary(domain=e, dtype=f64);
  target @ domain ← e;
}
```

The text form requires at least one parameter and one statement. In the abstract syntax, both lists can be empty.

<a id="rule-gtir-syn-function"></a>

**gtir-syn-function.** `f = λ(x, y) → e;` defines the function `f`. Only a lambda can be on the right-hand side.

<a id="rule-gtir-syn-temporary"></a>

**gtir-syn-temporary.** `t = temporary(domain=D, dtype=τ);` declares a field that exists only while the program runs. The dtype is a scalar type or a tuple of dtypes in braces, such as `{f64, {i32}}`.

<a id="rule-gtir-syn-set-at"></a>

**gtir-syn-set-at.** `t @ D ← e;` assigns the expression `e` to the target `t` on the domain `D`. Which expressions can be a target is a typing rule.

<a id="rule-gtir-syn-if-stmt"></a>

**gtir-syn-if-stmt.** `if (c) { ... } else { ... }` runs one of two lists of statements. The parentheses and both branches are required, but a branch can be empty.

## Scope of names

<a id="rule-gtir-syn-scope"></a>

**gtir-syn-scope.** Every `SymRef` in a program refers to a visible declaration. The builtins, the parameters, the functions and the temporaries of a program are visible in the whole program, and the parameters of a function or a lambda in its body. An inner declaration hides an outer one with the same name.

The order in which functions can refer to each other is a typing rule.

<a id="rule-gtir-syn-unique"></a>

**gtir-syn-unique.** The parameters of a lambda have different names, and so do those of a function. The builtins, parameters, functions and temporaries of a program share one scope, so none of them can have the name of another. The parameter of a lambda is in a scope of its own and can have any name, also that of a builtin. The name of the program itself is not in any scope.

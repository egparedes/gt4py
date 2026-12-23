# Definitions

A definition is a function decorated with one of the GT4Py decorators. This
chapter gives the abstract grammar of a definition, and states which functions
can be definitions: their parameters, their annotations and their return type.
The statements and expressions of the body are in {doc}`statements` and
{doc}`expressions`, and the constructs that cannot appear in a definition at
all are in {doc}`excluded`.

## Abstract grammar

The grammar below gives the forms of a field operator in the scalar fragment.
Scan operators and programs add to it in their own chapters.

```text
definition    ::= DECORATOR "def" NAME "(" [parameters] ")" ["->" ANNOTATION] ":" body
parameters    ::= parameter ("," parameter)* [","]
parameter     ::= NAME ":" ANNOTATION

body          ::= statement+
statement     ::= target "=" expression
                | target "=" (target "=")+ expression      -- proposed
                | NAME ":" ANNOTATION "=" expression
                | NAME ":" ANNOTATION                      -- proposed
                | "if" expression ":" body ("elif" expression ":" body)* ["else" ":" body]
                | "return" expression
                | "pass"
                | STRING
target        ::= NAME
                | element "," [element ("," element)* [","]]
element       ::= NAME | "*" NAME

expression    ::= NAME
                | INTEGER | FLOAT | "True" | "False"
                | expression "," [expression ("," expression)* [","]]
                | expression "[" ["-"] INTEGER "]"
                | expression "." NAME
                | NAME "(" [arguments] ")"
                | unary-op expression
                | expression binary-op expression
                | expression comparison-op expression
                | expression ("and" | "or") expression     -- proposed
                | expression "if" expression "else" expression
arguments     ::= expression ("," expression)* ("," keyword)* [","]
                | keyword ("," keyword)* [","]
keyword       ::= NAME "=" expression
unary-op      ::= "+" | "-" | "~" | "not"
binary-op     ::= "+" | "-" | "*" | "/" | "//" | "%" | "**" | "&" | "|" | "^"
comparison-op ::= "<" | "<=" | ">" | ">=" | "==" | "!="
```

The grammar is written over the syntax trees of Python's `ast` module, so
parentheses, line breaks and comments are not part of it, and a tuple is
parenthesized where Python needs it. Names, numbers and strings are Python's
[lexical grammar](https://docs.python.org/3/reference/lexical_analysis.html),
and precedence and associativity are Python's
[operator precedence](https://docs.python.org/3/reference/expressions.html#operator-precedence).
`DECORATOR` is a decorator that applies `gtx.field_operator`, and
`ANNOTATION` is an expression that Python evaluates to a type
({ref}`rule-type-annotation`).

A form outside the grammar is rejected; the constructs of Python that are left
out are listed in {doc}`excluded`. The grammar does not make a definition
valid: the rules of each chapter constrain its productions further.

- *Definitions and parameters*: {ref}`rule-def-unit`,
  {ref}`rule-def-param-annotation`, {ref}`rule-def-return`. The parameter
  forms are those of {ref}`rule-def-param-kind`, which is proposed: GT4Py
  accepts more forms today.
- *Statements*: {ref}`rule-stmt-assign` and {ref}`rule-stmt-unpack` for
  targets, of which at most one element is starred;
  {ref}`rule-stmt-assign-chained`, {ref}`rule-stmt-declare` and
  {ref}`rule-stmt-declare-bare` for the other forms of assignment;
  {ref}`rule-stmt-if`, {ref}`rule-stmt-return`, {ref}`rule-stmt-reachable` and
  {ref}`rule-stmt-no-effect`. A string statement is valid anywhere in a body.
- *Expressions*: {ref}`rule-expr-name` for names; {doc}`literals` for numbers
  and booleans; {ref}`rule-type-tuple-nonempty` for tuples, which have at
  least one element; {ref}`rule-type-tuple-index` for indexing;
  {ref}`rule-expr-attribute` for the field of a named collection and the
  attribute of a module or an `Enum` class;
  {ref}`rule-expr-call` and {ref}`rule-lit-constructor` for calls; the
  operator table of {doc}`expressions` for the operators, and
  {ref}`rule-expr-boolop` and {ref}`rule-expr-ifexp` for `and`, `or` and the
  conditional expression. A comparison has two operands.

The productions marked *proposed* are those of proposed rules: GT4Py does not
implement them yet.

The callee of a call is a name: calling a function through a module
attribute, as in `gtx.float64(2.0)`, is rejected ({ref}`rule-expr-call`).

<!-- generated: rules-syntax -->

| Rule                                                    | Statement                                                         | Status                                              |
| ------------------------------------------------------- | ----------------------------------------------------------------- | --------------------------------------------------- |
| {ref}`def-unit <rule-def-unit>`                         | A definition is one decorated function and the values it captures | implemented                                         |
| {ref}`def-param-annotation <rule-def-param-annotation>` | Every parameter is annotated with a parameter type                | implemented                                         |
| {ref}`def-param-kind <rule-def-param-kind>`             | Parameters are positional-or-keyword, without defaults            | proposed (issue draft `18-parameter-kinds-and-str`) |
| {ref}`def-return <rule-def-return>`                     | A return annotation, if present, equals the deduced return type   | implemented                                         |

<!-- end generated: rules-syntax -->

(rule-def-unit)=

## `def-unit`: the unit of the reference

A definition is one function decorated with `gtx.field_operator`,
`gtx.scan_operator` or `gtx.program`, together with the module-level values
that its body reads: other definitions, Python numbers and booleans, and
values of a dtype, such as `float32(0.5)`. A value can also be read as an
attribute of a module or of an `Enum` class, as in `math.pi`
({ref}`rule-expr-attribute`). The values are captured when the function is
decorated.

```{literalinclude} ../../../../tests/next_tests/reference_cases/syntax/def_unit_capture.py
:start-at: import
:caption: Accepted: a definition that captures a module-level number (`syntax/def_unit_capture`)
```

```{literalinclude} ../../../../tests/next_tests/reference_cases/syntax/def_unit_capture_dtype.py
:start-at: import
:caption: Accepted: a captured value of a dtype keeps its dtype (`syntax/def_unit_capture_dtype`)
```

**Known defect.** A captured number or value of a dtype is computed correctly
in embedded execution, but fails to lower on the compiled backends
(`roundtrip`, `gtfn`, DaCe); numbers read through a `FrozenNamespace` or an
`Enum` class lower (issue draft 30). The value cases
`syntax/def_unit_capture_values` and `syntax/def_unit_capture_dtype_values`
are expected failures there (marker `uses_captured_scalar`).

(rule-def-param-annotation)=

## `def-param-annotation`: annotated parameters

Every parameter is annotated, and its annotation denotes a parameter type
({ref}`rule-type-param`). A parameter may have the name of a Python builtin.

```{literalinclude} ../../../../tests/next_tests/reference_cases/syntax/def_param_unannotated.py
:start-at: import
:caption: Rejected: a parameter without annotation (`syntax/def_param_unannotated`)
```

(rule-def-param-kind)=

## `def-param-kind`: parameter kinds

Every parameter is a positional-or-keyword parameter without a default. A
definition has no `*args`, no `**kwargs`, no keyword-only and no
positional-only parameters, and no parameter defaults.

**Proposed.** GT4Py accepts parameter defaults, `*args` and `**kwargs` today,
and crashes on keyword-only parameters (issue drafts 18 and 05). It already
rejects positional-only parameters, with a misleading message.

```{literalinclude} ../../../../tests/next_tests/reference_cases/syntax/def_param_default.py
:start-at: import
:caption: Rejected: a parameter default (`syntax/def_param_default`)
```

(rule-def-return)=

## `def-return`: the return type

The return annotation is optional. Without it, the return type is the type of
the returned values ({ref}`rule-stmt-return`). With it, that type must equal
the annotation. The annotation is not a context for a returned literal: Python
ignores it, and `def f() -> int32: return 1` is rejected
({ref}`rule-lit-no-dtype`).

```{literalinclude} ../../../../tests/next_tests/reference_cases/syntax/def_return_deduced.py
:start-at: import
:caption: Accepted: the return type is deduced (`syntax/def_return_deduced`)
```

```{literalinclude} ../../../../tests/next_tests/reference_cases/syntax/def_return_mismatch.py
:start-at: import
:caption: Rejected: the annotation differs from the returned type (`syntax/def_return_mismatch`)
```

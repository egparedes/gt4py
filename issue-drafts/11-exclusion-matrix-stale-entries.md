# test[next]: the exclusion matrix never notices an entry that is no longer needed

> **Status of this draft:** open PR #3082 ("test[next]: apply exclusion-matrix
> xfails as strict markers") fixes this, and reports 205 formerly xfailed
> items that now pass. File this issue only if #3082 does not merge.

**Reproduced at:** `main` `a4b2d1f34` (gt4py `1.2.7.post7+a4b2d1f34`),
CPython 3.12.13, Linux.

## Reproducer

A test that passes on every backend, but carries a marker that the exclusion
matrix lists as an XFAIL for embedded backends:

```python
# test_stale_matrix_entry.py (run from the repository root with PYTHONPATH=tests)
import pathlib

import pytest

from next_tests.integration_tests.cases_utils import exec_alloc_descriptor  # noqa: F401

RAN = pathlib.Path(__file__).with_suffix(".ran")


@pytest.mark.checks_specific_error  # XFAIL for embedded backends in BACKEND_SKIP_TEST_MATRIX
def test_body_that_passes(exec_alloc_descriptor):
    RAN.write_text("body ran")
    assert True
```

```
pytest -c pyproject.toml --rootdir=. -q -rA test_stale_matrix_entry.py -k definitions.numpy_execution
```

## Observed

```
XFAIL ::test_body_that_passes[definitions.numpy_execution] - 'checks_specific_error' tests not supported by ...
1 xfailed
```

The `.ran` file is not created: the body never ran. On `roundtrip`, the same
test passes and creates the file.

## Expected

`xfail_strict = true` is set in `pyproject.toml`. The comment at
`tests/next_tests/definitions.py:221-230` says that adding a matrix marker to a
test that passes on a listed backend "turns it into an unexpected pass (xpass)
and FAILS". For that to hold, the body has to run, and a passing body has to be
reported as `XPASS(strict)` and fail.

## Where

`tests/next_tests/integration_tests/cases_utils.py:160-162`,
`exec_alloc_descriptor`:

```python
if marker == next_tests.definitions.ALL or request.node.get_closest_marker(marker):
    skip_mark(msg.format(marker=marker, backend=backend_id))
```

`skip_mark` is `pytest.xfail` or `pytest.skip`. Called inside a fixture,
`pytest.xfail()` ends the test at once. A declarative mark gives the strict
behaviour, and a small experiment confirmed it:

```python
request.applymarker(pytest.mark.xfail(strict=True, reason=...))
```

This is what #3082 does.

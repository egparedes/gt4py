# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

import inspect

import pytest

from gt4py.next import utils


class TestArgsCanonicalizer:
    @pytest.fixture(autouse=True)
    def setup(self, request):
        def func(a, /, b, *, c, d):
            return a + b + c + d

        self.func = func
        self.func_signature = inspect.signature(func)
        self.canonicalizer = utils.make_args_canonicalizer(
            self.func_signature, name=self.func.__name__
        )

    def test_canonical_form(self):
        args, kwargs = (1, 2), {"c": 3, "d": 4}
        bound_args = self.func_signature.bind(*args, **kwargs)
        canonical_form = bound_args.args, bound_args.kwargs
        assert self.canonicalizer(*args, **kwargs) == canonical_form

        args, kwargs = (1,), {"c": 3, "d": 4, "b": 2}
        bound_args = self.func_signature.bind(*args, **kwargs)
        canonical_form = bound_args.args, bound_args.kwargs
        assert self.canonicalizer(*args, **kwargs) == canonical_form

    def test_wrong_input(self):
        with pytest.raises(TypeError, match="missing 1 required keyword-only argument: 'c'"):
            self.canonicalizer(*(1, 2), **{"d": 4})

        with pytest.raises(TypeError, match="got an unexpected keyword argument 'foo'"):
            self.canonicalizer(*(1, 2), **{"d": 4, "foo": 5})

        with pytest.raises(
            TypeError, match="got some positional-only arguments passed as keyword arguments: 'a'"
        ):
            self.canonicalizer(*(2,), **{"a": 1, "c": 3, "d": 4})

        with pytest.raises(TypeError, match="takes 2 positional arguments but 5 were given"):
            self.canonicalizer(*(1, 2, 3, 4, 5), **{})

    def test_empty_signature(self):
        def func():
            return 42

        canonicalizer = utils.make_args_canonicalizer(inspect.signature(func), name=func.__name__)
        assert canonicalizer() == ((), {})

    def pass_through_signature(self):
        def func(*all_pos_args, **all_kwargs):
            return 42

        canonicalizer = utils.make_args_canonicalizer(inspect.signature(func), name=func.__name__)
        assert canonicalizer(1, 2, 3, foo="foo value", bar="bar value") == (
            (1, 2, 3),
            {"foo": "foo value", "bar": "bar_value"},
        )


def test_make_args_canonicalizer_for_function():
    def func(a, /, b, *, c, d):
        return a + b + c + d

    canonicalizer = utils.make_args_canonicalizer_for_function(func)

    args, kwargs = (1,), {"c": 3, "d": 4, "b": 2}
    bound_args = inspect.signature(func).bind(*args, **kwargs)
    canonical_form = bound_args.args, bound_args.kwargs
    assert canonicalizer(*args, **kwargs) == canonical_form

    # Test caching
    assert canonicalizer is utils.make_args_canonicalizer_for_function(func)


def test_canonicalize_call_args():
    def func(a, /, b, *, c, d):
        return a + b + c + d

    args, kwargs = (1,), {"c": 3, "d": 4, "b": 2}
    bound_args = inspect.signature(func).bind(*args, **kwargs)
    canonical_form = bound_args.args, bound_args.kwargs
    assert utils.canonicalize_call_args(func, args, kwargs) == canonical_form

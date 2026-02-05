# -*- coding: utf-8 -*-

import pytest

from opentopography_api.skeleton import fib

__author__ = "hhames"
__copyright__ = "hhames"
__license__ = "mit"


def test_fib():
    assert fib(1) == 1
    assert fib(2) == 1
    assert fib(7) == 13
    with pytest.raises(AssertionError):
        fib(-10)

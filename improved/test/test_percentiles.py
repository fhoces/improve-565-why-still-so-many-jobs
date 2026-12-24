"""Tests of the two calculations behind Figures 4 and 5, on made-up numbers. usage: python3 test/test_percentiles.py"""
import importlib
import os
import sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "code"))
m = importlib.import_module("04_occ_percentiles")
x = np.arange(1, 101, dtype=float)
assert np.allclose(m.lowess(3 - 2 * x, x), 3 - 2 * x)                    # a straight line comes back unchanged
y = np.random.default_rng(1).normal(size=100)
i, k = 10, 37                                                            # one point against a direct weighted fit
xs, ys = x[:i + k + 1], y[:i + k + 1]
w = (1 - (abs(xs - x[i]) / (1.0001 * k)) ** 3) ** 3
b = np.polyfit(xs, ys, 1, w=np.sqrt(w))
assert abs(np.polyval(b, x[i]) - m.lowess(y, x)[i]) < 1e-9
emp = np.zeros(1000)
emp[[5, 6, 7]] = 0.5, 50.25, 49.25
s = m.split(emp, np.array([6, 5, 7]))
assert np.allclose(s @ emp, 1) and np.allclose(s.sum(axis=0)[[5, 6, 7]], 1)
assert np.isclose(s[50, 6] * 50.25, 0.25) and np.isclose(s[50, 5], 1)    # percentile 51 holds the end of 6, all of 5
print("pass: smoother and split into percentiles")

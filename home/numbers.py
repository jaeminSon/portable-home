"""Two loops that have to be fast. The page has its own versions of them (page/numbers.js); everything else is translated (home/translate.py)."""
from operator import mul

try:
    from math import sumprod
except ImportError:                                             # Python 3.11
    def sumprod(a, b):
        return sum(map(mul, a, b))


def zeros(n):
    return [0.0] * n


def dot(a, i, b, j, n):
    """a[i] b[j] + a[i+1] b[j+1] + ... , n terms"""
    return sumprod(a[i:i + n], b[j:j + n])


def add_scaled(a, i, b, factor):
    """a[i], a[i+1] ... += factor times all of b"""
    n = len(b)
    a[i:i + n] = [x + factor * y for x, y in zip(a[i:i + n], b)]

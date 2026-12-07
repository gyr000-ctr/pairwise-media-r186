import math
import time

import pytest

import q25_octnormal as pkg


def bad(fn):
    try:
        fn()
    except ValueError:
        return True
    return False


def close(a, b, eps=1e-9):
    return all(abs(x - y) <= eps for x, y in zip(a, b))


def angle(a, b):
    d = sum(x * y for x, y in zip(a, b))
    d = 1.0 if d > 1.0 else (-1.0 if d < -1.0 else d)
    return math.degrees(math.acos(d))


CASES = [
    ("正 z 轴", lambda: close(pkg.encode((0.0, 0.0, 1.0)), (0.0, 0.0)) and close(pkg.decode(0.0, 0.0), (0.0, 0.0, 1.0))),
    ("负 z 轴", lambda: close(pkg.decode(*pkg.encode((0.0, 0.0, -1.0))), (0.0, 0.0, -1.0))),
    ("正 x 轴", lambda: close(pkg.decode(*pkg.encode((1.0, 0.0, 0.0))), (1.0, 0.0, 0.0))),
    ("负 x 轴", lambda: close(pkg.decode(*pkg.encode((-1.0, 0.0, 0.0))), (-1.0, 0.0, 0.0))),
    ("正 y 轴", lambda: close(pkg.decode(*pkg.encode((0.0, 1.0, 0.0))), (0.0, 1.0, 0.0))),
    ("负 y 轴", lambda: close(pkg.decode(*pkg.encode((0.0, -1.0, 0.0))), (0.0, -1.0, 0.0))),
    ("对角线往返", lambda: close(pkg.decode(*pkg.encode((1.0, 1.0, 1.0))), pkg.decode(*pkg.encode((1.0, 1.0, 1.0)))) and angle(pkg.decode(*pkg.encode((1.0, 1.0, 1.0))), (0.5773502691896258, 0.5773502691896258, 0.5773502691896258)) <= 1e-6),
    ("非单位先归一化", lambda: close(pkg.encode((0.0, 0.0, 5.0)), (0.0, 0.0))),
    ("量化端点", lambda: pkg.quantize(-1.0, 1.0, 8) == (0, 255) and close(pkg.dequantize(0, 255, 8), (-1.0, 1.0))),
    ("量化往返误差", lambda: close(pkg.dequantize(*pkg.quantize(*pkg.encode((0.6, 0.0, 0.8)), 10), 10), pkg.encode((0.6, 0.0, 0.8)), 0.002)),
    ("位宽越高越准", lambda: angle(pkg.snap((0.3, 0.5, 0.8), 12), (0.3, 0.5, 0.8)) <= angle(pkg.snap((0.3, 0.5, 0.8), 8), (0.3, 0.5, 0.8))),
    ("零向量报错", lambda: bad(lambda: pkg.encode((0.0, 0.0, 0.0)))),
    ("非法分量", lambda: bad(lambda: pkg.encode((0.0, 0.0, float("nan")))) and bad(lambda: pkg.encode((0.0, 0.0)))),
    ("非法位宽", lambda: bad(lambda: pkg.quantize(0.0, 0.0, 1)) and bad(lambda: pkg.dequantize(0, 0, 17)) and bad(lambda: pkg.quantize(0.0, 0.0, 256))),
    ("索引越界", lambda: bad(lambda: pkg.dequantize(-1, 0, 8)) and bad(lambda: pkg.dequantize(0, 300, 8))),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True

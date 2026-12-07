import math
import time

import pytest

import q25_twoik as pkg


def bad(fn):
    try:
        fn()
    except ValueError:
        return True
    return False


def close(a, b, eps=1e-9):
    return len(a) == len(b) and all(abs(x - y) <= eps for x, y in zip(a, b))


def dist(a, b):
    return sum((a[i] - b[i]) ** 2 for i in range(len(a))) ** 0.5


CASES = [
    ("完全可达", lambda: close(pkg.solve((0.0, 0.0), (0.0, 1.0), 1.0, 1.0, (0.1, 0.0))[1], (0.0, 1.0))),
    ("前骨长度守恒", lambda: abs(dist((0.0, 0.0), pkg.solve((0.0, 0.0), (0.0, 1.0), 1.0, 1.0, (0.1, 0.0))[0]) - 1.0) <= 1e-9),
    ("末骨长度守恒", lambda: abs(dist(pkg.solve((0.0, 0.0), (0.0, 1.0), 1.0, 1.0, (0.1, 0.0))[0], (0.0, 1.0)) - 1.0) <= 1e-9),
    ("伸直时共线", lambda: close(pkg.solve((0.0, 0.0), (2.0, 0.0), 1.0, 1.0)[0], (1.0, 0.0)) and close(pkg.solve((0.0, 0.0), (2.0, 0.0), 1.0, 1.0)[1], (2.0, 0.0))),
    ("够不到钳到最远", lambda: close(pkg.solve((0.0, 0.0), (5.0, 0.0), 1.0, 1.0)[1], (2.0, 0.0))),
    ("太近钳到最短", lambda: pkg.solve((0.0, 0.0), (0.1, 0.0), 1.0, 0.5)[1] == (0.5, 0.0)),
    ("极向量决定弯向", lambda: pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (0.0, 1.0))[0][1] > 0 and pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (0.0, -1.0))[0][1] < 0),
    ("极向量镜像", lambda: close(pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (0.0, 1.0))[0], (pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (0.0, -1.0))[0][0], -pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (0.0, -1.0))[0][1]))),
    ("三维求解", lambda: abs(dist((0.0, 0.0, 0.0), pkg.solve((0.0, 0.0, 0.0), (0.0, 1.0, 1.0), 1.0, 1.0)[0]) - 1.0) <= 1e-9),
    ("目标与根重合", lambda: all(abs(dist((1.0, 1.0), pkg.solve((1.0, 1.0), (1.0, 1.0), 1.0, 1.0)[0]) - 1.0) <= 1e-9 for _ in (0,))),
    ("骨长非法", lambda: bad(lambda: pkg.solve((0.0, 0.0), (1.0, 0.0), 0.0, 1.0)) and bad(lambda: pkg.solve((0.0, 0.0), (1.0, 0.0), 1.0, -2.0))),
    ("点非法", lambda: bad(lambda: pkg.solve((0.0, 0.0), (float("inf"), 0.0), 1.0, 1.0))),
    ("维度不一致", lambda: bad(lambda: pkg.solve((0.0, 0.0), (1.0, 0.0, 0.0), 1.0, 1.0))),
    ("单点目标在根上沿 x", lambda: abs(dist((0.0, 0.0), pkg.solve((0.0, 0.0), (0.5, 0.0), 1.0, 1.0)[0]) - 1.0) <= 1e-9),
    ("极向量共线不崩", lambda: all(abs(v) < 1e9 for v in pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (9.0, 0.0))[0])),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True

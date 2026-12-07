import math
import time

import pytest

import q25_twoik as pkg


def raises(exc, prefix, fn):
    try:
        fn()
    except exc as e:
        return str(e).startswith(prefix)
    except Exception:
        return False
    return False


def close(a, b, eps=1e-9):
    return len(a) == len(b) and all(abs(x - y) <= eps for x, y in zip(a, b))


def dist(a, b):
    return sum((a[i] - b[i]) ** 2 for i in range(len(a))) ** 0.5


CASES = [
    ("完全可达末端精确", lambda: pkg.solve((0.0, 0.0), (0.0, 1.0), 1.0, 1.0, (0.1, 0.0))[1] == (0.0, 1.0)),
    ("三约束同时成立", lambda: all(abs(dist((0.0, 0.0), r[0]) - 1.0) <= 1e-9 and abs(dist(r[0], r[1]) - 1.0) <= 1e-9 and close(r[1], (0.0, 1.0)) for r in (pkg.solve((0.0, 0.0), (0.0, 1.0), 1.0, 1.0, (0.1, 0.0)),))),
    ("伸直时共线", lambda: close(pkg.solve((0.0, 0.0), (2.0, 0.0), 1.0, 1.0)[0], (1.0, 0.0)) and pkg.solve((0.0, 0.0), (2.0, 0.0), 1.0, 1.0)[1] == (2.0, 0.0)),
    ("够不到钳到最远", lambda: pkg.solve((0.0, 0.0), (5.0, 0.0), 1.0, 1.0)[1] == (2.0, 0.0) and abs(dist((0.0, 0.0), pkg.solve((0.0, 0.0), (5.0, 0.0), 1.0, 1.0)[0]) - 1.0) <= 1e-9),
    ("太近钳到最短", lambda: pkg.solve((0.0, 0.0), (0.1, 0.0), 1.0, 0.5)[1] == (0.5, 0.0) and abs(dist(pkg.solve((0.0, 0.0), (0.1, 0.0), 1.0, 0.5)[0], (0.5, 0.0)) - 0.5) <= 1e-9),
    ("极向量决定弯向", lambda: pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (0.0, 1.0))[0][1] > 0 and pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (0.0, -1.0))[0][1] < 0),
    ("极向量反向精确镜像", lambda: abs(pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (0.0, 1.0))[0][0] - pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (0.0, -1.0))[0][0]) <= 1e-12 and abs(pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (0.0, 1.0))[0][1] + pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (0.0, -1.0))[0][1]) <= 1e-12),
    ("极向量正倍数不动", lambda: pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (0.0, 1.0))[0] == pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (0.0, 5.0))[0] and pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (0.0, 0.25))[0] == pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (0.0, 1.0))[0]),
    ("三维求解三约束", lambda: all(abs(dist((0.0, 0.0, 0.0), pkg.solve((0.0, 0.0, 0.0), (0.0, 1.0, 1.0), 1.0, 1.0)[0]) - 1.0) <= 1e-9 and abs(dist(pkg.solve((0.0, 0.0, 0.0), (0.0, 1.0, 1.0), 1.0, 1.0)[0], pkg.solve((0.0, 0.0, 0.0), (0.0, 1.0, 1.0), 1.0, 1.0)[1]) - 1.0) <= 1e-9 for _ in (0,))),
    ("目标与根重合", lambda: pkg.solve((1.0, 1.0), (1.0, 1.0), 1.0, 1.0)[1] == (1.0, 1.0) and abs(dist((1.0, 1.0), pkg.solve((1.0, 1.0), (1.0, 1.0), 1.0, 1.0)[0]) - 1.0) <= 1e-9 and abs(dist(pkg.solve((1.0, 1.0), (1.0, 1.0), 1.0, 1.0)[0], (1.0, 1.0)) - 1.0) <= 1e-9),
    ("骨长非法与类型", lambda: raises(ValueError, "骨长", lambda: pkg.solve((0.0, 0.0), (1.0, 0.0), 0.0, 1.0)) and raises(ValueError, "骨长", lambda: pkg.solve((0.0, 0.0), (1.0, 0.0), 1.0, -2.0)) and raises(TypeError, "骨长类型", lambda: pkg.solve((0.0, 0.0), (1.0, 0.0), "1", 1.0))),
    ("点维度与点分量", lambda: raises(ValueError, "根维度", lambda: pkg.solve((0.0,), (1.0, 0.0), 1.0, 1.0)) and raises(TypeError, "根分量", lambda: pkg.solve((0.0, "x"), (1.0, 0.0), 1.0, 1.0)) and raises(TypeError, "目标分量", lambda: pkg.solve((0.0, 0.0), (1.0, None), 1.0, 1.0))),
    ("非有限与维度不一致", lambda: raises(ValueError, "非有限", lambda: pkg.solve((0.0, 0.0), (float("inf"), 0.0), 1.0, 1.0)) and raises(ValueError, "维度", lambda: pkg.solve((0.0, 0.0), (1.0, 0.0, 0.0), 1.0, 1.0))),
    ("极向量维度与分量", lambda: raises(ValueError, "极向量维度", lambda: pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (1.0,))) and raises(TypeError, "极向量分量", lambda: pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (1.0, "x"))) and raises(ValueError, "极向量维度", lambda: pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (0.0, 0.0, 0.0)))),
    ("极向量共线退化", lambda: all(abs(v) < 1e9 for v in pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (9.0, 0.0))[0]) and abs(dist((0.0, 0.0), pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (9.0, 0.0))[0]) - 2.0) <= 1e-9 and abs(dist(pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (9.0, 0.0))[0], (2.0, 0.0)) - 2.0) <= 1e-9),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True

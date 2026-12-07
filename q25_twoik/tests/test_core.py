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


def table_once():
    pkg.reset_stats()
    ok = True
    for i in range(200):
        j, e = pkg.solve((0.0, 0.0), (0.2 + 0.01 * i, 0.5), 1.0, 1.0, (0.0, 1.0))
        ok = ok and abs(dist((0.0, 0.0), j) - 1.0) <= 1e-9 and abs(dist(j, e) - 1.0) <= 1e-9
    ok = ok and pkg.evaluations() == 1
    pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 3.0, (0.0, 1.0))
    ok = ok and pkg.evaluations() == 2
    pkg.solve((0.0, 0.0), (2.0, 0.0), 1.0, 1.0, (0.0, 1.0))
    return ok and pkg.evaluations() == 2


def table_evict():
    pkg.reset_stats()
    for i in range(9):
        pkg.solve((0.0, 0.0), (1.0, 0.0), 1.0 + i * 0.1, 1.0)
    a = pkg.evaluations()
    pkg.solve((0.0, 0.0), (1.0, 0.0), 1.0, 1.0)
    b = pkg.evaluations()
    pkg.solve((0.0, 0.0), (1.0, 0.0), 1.0, 1.0)
    c = pkg.evaluations()
    pkg.reset_stats()
    return a == 9 and b == 10 and c == 10 and pkg.evaluations() == 0


def snap_nodes():
    pkg.reset_stats()
    ok = True
    for d in (0.7, 1.3, 1.9):
        j, e = pkg.solve((0.0, 0.0), (d, 0.0), 1.0, 1.0)
        k = int(round(d * 4096 / 2.0))
        want = 0.0 + 2.0 * k / 4096
        ok = ok and abs(dist((0.0, 0.0), e) - want) <= 1e-12
        ok = ok and abs(dist((0.0, 0.0), e) - d) <= 2.0 / 8192 + 1e-12
        ok = ok and abs(dist((0.0, 0.0), j) - 1.0) <= 1e-9 and abs(dist(j, e) - 1.0) <= 1e-9
    ok = ok and pkg.evaluations() == 1
    return ok


def ik_perf():
    pkg.reset_stats()
    t0 = time.perf_counter()
    for i in range(3000):
        pkg.solve((0.0, 0.0), (0.5 + 0.0005 * i, 0.6), 1.0, 1.0, (0.0, 1.0))
    dt = time.perf_counter() - t0
    return dt < 0.4 and pkg.evaluations() == 1


CASES = [
    ("完全可达末端精确", lambda: pkg.solve((0.0, 0.0), (0.0, 1.0), 1.0, 1.0, (0.1, 0.0))[1] == (0.0, 1.0)),
    ("三约束同时成立", lambda: all(abs(dist((0.0, 0.0), r[0]) - 1.0) <= 1e-9 and abs(dist(r[0], r[1]) - 1.0) <= 1e-9 and close(r[1], (0.0, 1.0)) for r in (pkg.solve((0.0, 0.0), (0.0, 1.0), 1.0, 1.0, (0.1, 0.0)),)) and all(abs(dist((0.0, 0.0, 0.0), pkg.solve((0.0, 0.0, 0.0), (0.0, 1.0, 1.0), 1.0, 1.0)[0]) - 1.0) <= 1e-9 and abs(dist(pkg.solve((0.0, 0.0, 0.0), (0.0, 1.0, 1.0), 1.0, 1.0)[0], pkg.solve((0.0, 0.0, 0.0), (0.0, 1.0, 1.0), 1.0, 1.0)[1]) - 1.0) <= 1e-9 for _ in (0,))),
    ("伸直共线与够不到", lambda: close(pkg.solve((0.0, 0.0), (2.0, 0.0), 1.0, 1.0)[0], (1.0, 0.0)) and pkg.solve((0.0, 0.0), (2.0, 0.0), 1.0, 1.0)[1] == (2.0, 0.0) and pkg.solve((0.0, 0.0), (5.0, 0.0), 1.0, 1.0)[1] == (2.0, 0.0) and abs(dist((0.0, 0.0), pkg.solve((0.0, 0.0), (5.0, 0.0), 1.0, 1.0)[0]) - 1.0) <= 1e-9),
    ("太近钳到最短", lambda: pkg.solve((0.0, 0.0), (0.1, 0.0), 1.0, 0.5)[1] == (0.5, 0.0) and abs(dist(pkg.solve((0.0, 0.0), (0.1, 0.0), 1.0, 0.5)[0], (0.5, 0.0)) - 0.5) <= 1e-9),
    ("极向量弯向与镜像", lambda: pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (0.0, 1.0))[0][1] > 0 and pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (0.0, -1.0))[0][1] < 0 and abs(pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (0.0, 1.0))[0][0] - pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (0.0, -1.0))[0][0]) <= 1e-12 and abs(pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (0.0, 1.0))[0][1] + pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (0.0, -1.0))[0][1]) <= 1e-12),
    ("极向量正倍数不动", lambda: pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (0.0, 1.0))[0] == pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (0.0, 5.0))[0] and pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (0.0, 0.25))[0] == pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (0.0, 1.0))[0]),
    ("目标与根重合", lambda: pkg.solve((1.0, 1.0), (1.0, 1.0), 1.0, 1.0)[1] == (1.0, 1.0) and abs(dist((1.0, 1.0), pkg.solve((1.0, 1.0), (1.0, 1.0), 1.0, 1.0)[0]) - 1.0) <= 1e-9 and abs(dist(pkg.solve((1.0, 1.0), (1.0, 1.0), 1.0, 1.0)[0], (1.0, 1.0)) - 1.0) <= 1e-9),
    ("距离吸附到节点", lambda: snap_nodes()),
    ("角度表只建一次", lambda: table_once()),
    ("淘汰与重置", lambda: table_evict()),
    ("骨长非法与类型", lambda: raises(ValueError, "骨长", lambda: pkg.solve((0.0, 0.0), (1.0, 0.0), 0.0, 1.0)) and raises(ValueError, "骨长", lambda: pkg.solve((0.0, 0.0), (1.0, 0.0), 1.0, -2.0)) and raises(TypeError, "骨长类型", lambda: pkg.solve((0.0, 0.0), (1.0, 0.0), "1", 1.0))),
    ("点维度与点分量", lambda: raises(ValueError, "根维度", lambda: pkg.solve((0.0,), (1.0, 0.0), 1.0, 1.0)) and raises(TypeError, "根分量", lambda: pkg.solve((0.0, "x"), (1.0, 0.0), 1.0, 1.0)) and raises(TypeError, "目标分量", lambda: pkg.solve((0.0, 0.0), (1.0, None), 1.0, 1.0))),
    ("非有限与维度不一致", lambda: raises(ValueError, "非有限", lambda: pkg.solve((0.0, 0.0), (float("inf"), 0.0), 1.0, 1.0)) and raises(ValueError, "维度", lambda: pkg.solve((0.0, 0.0), (1.0, 0.0, 0.0), 1.0, 1.0))),
    ("极向量维度与共线", lambda: raises(ValueError, "极向量维度", lambda: pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (1.0,))) and raises(TypeError, "极向量分量", lambda: pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (1.0, "x"))) and abs(dist((0.0, 0.0), pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (9.0, 0.0))[0]) - 2.0) <= 1e-9 and abs(dist(pkg.solve((0.0, 0.0), (2.0, 0.0), 2.0, 2.0, (9.0, 0.0))[0], (2.0, 0.0)) - 2.0) <= 1e-9),
    ("性能门槛", lambda: ik_perf()),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True

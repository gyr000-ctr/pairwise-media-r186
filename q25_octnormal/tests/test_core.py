import math
import time

import pytest

import q25_octnormal as pkg


def raises(exc, prefix, fn):
    try:
        fn()
    except exc as e:
        return str(e).startswith(prefix)
    except Exception:
        return False
    return False


def close(a, b, eps=1e-9):
    return all(abs(x - y) <= eps for x, y in zip(a, b))


def angle(a, b):
    d = sum(x * y for x, y in zip(a, b))
    n = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    d = d / n if n else 0.0
    d = 1.0 if d > 1.0 else (-1.0 if d < -1.0 else d)
    return math.degrees(math.acos(d))


def grid_ok(bits):
    hi = (1 << bits) - 1
    return all(pkg.quantize(*pkg.dequantize(k, hi - k, bits), bits) == (k, hi - k) for k in range(hi + 1))


def cells_key(n, cells):
    u, v = pkg.encode(n)
    cu = min(cells - 1, max(0, int((u + 1.0) * 0.5 * cells)))
    cv = min(cells - 1, max(0, int((v + 1.0) * 0.5 * cells)))
    return ((2 if u < 0 else 0) + (1 if v < 0 else 0), cu, cv)


def pool(n):
    out = []
    for i in range(n):
        a = i * 2.399963229728653
        z = 2.0 * ((i * 0.6180339887498949) % 1.0) - 1.0
        r = math.sqrt(max(0.0, 1.0 - z * z))
        out.append((r * math.cos(a), r * math.sin(a), z))
    return out


def index_matches(cells):
    px = pool(360)
    idx = pkg.NormalIndex(9, cells)
    for n in px:
        idx.add(n)
    ok = True
    limit = len(px) if cells == 1 else len(px) // 8
    for i in (0, 91, 180, 271):
        want = [j for j, p in enumerate(px) if cells_key(p, cells) == cells_key(px[i], cells)]
        idx.reset_stats()
        got = idx.lookup(px[i])
        ok = ok and got == want and idx.visited() == len(want) and len(want) < limit
    return ok


def index_granularity():
    px = pool(360)
    coarse = pkg.NormalIndex(8, 1)
    fine = pkg.NormalIndex(8, 16)
    for n in px:
        coarse.add(n)
        fine.add(n)
    wide = len(coarse.lookup(px[5]))
    tight = len(fine.lookup(px[5]))
    want = len([j for j, p in enumerate(px) if cells_key(p, 16) == cells_key(px[5], 16)])
    return wide > tight and tight == want and fine.visited() == want and coarse.visited() == wide


def index_stats():
    px = pool(360)
    idx = pkg.NormalIndex(8, 4)
    for n in px:
        idx.add(n)
    ok = idx.visited() == 0
    a = len(idx.lookup(px[10]))
    b = len(idx.lookup(px[11]))
    ok = ok and a > 0 and idx.visited() == a + b
    idx.reset_stats()
    ok = ok and idx.visited() == 0
    c = idx.lookup(px[10])
    return ok and len(c) == a and idx.visited() == a


def index_perf():
    px = pool(10000)
    idx = pkg.NormalIndex(8, 16)
    t0 = time.perf_counter()
    for n in px:
        idx.add(n)
    for n in px:
        idx.lookup(n)
    dt = time.perf_counter() - t0
    return dt < 0.4 and idx.visited() > 0 and idx.visited() < len(px) * len(px) // 4


NS = [(0.0, 0.0, 1.0), (0.0, 0.0, -1.0), (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0),
      (0.0, 1.0, 0.0), (0.0, -1.0, 0.0), (0.6, 0.0, 0.8), (-0.36, 0.48, -0.8),
      (0.2672612419124244, 0.5345224838248488, 0.8017837257372732)]
QS = [(-1.0, 1.0), (0.0, 0.0), (0.37, -0.62), (0.999, -0.001), (-0.5, -0.5)]


CASES = [
    ("正负 z 轴与外圈", lambda: close(pkg.encode((0.0, 0.0, 1.0)), (0.0, 0.0)) and close(pkg.decode(0.0, 0.0), (0.0, 0.0, 1.0)) and close(pkg.decode(*pkg.encode((0.0, 0.0, -1.0))), (0.0, 0.0, -1.0)) and abs(pkg.encode((0.0, 0.0, -1.0))[0]) + abs(pkg.encode((0.0, 0.0, -1.0))[1]) >= 1.0 - 1e-12),
    ("六轴往返", lambda: all(close(pkg.decode(*pkg.encode(n)), n, 1e-12) for n in NS[:6])),
    ("半平面与角度", lambda: all(((n[2] >= 0.0) == (abs(pkg.encode(n)[0]) + abs(pkg.encode(n)[1]) <= 1.0 + 1e-12)) for n in NS) and all(angle(pkg.decode(*pkg.encode(n)), n) <= 1e-6 for n in NS)),
    ("非单位先归一化", lambda: close(pkg.encode((0.0, 0.0, 5.0)), (0.0, 0.0)) and close(pkg.decode(*pkg.encode((0.0, 0.0, -5.0))), (0.0, 0.0, -1.0))),
    ("量化端点与误差", lambda: pkg.quantize(-1.0, 1.0, 8) == (0, 255) and pkg.dequantize(0, 255, 8) == (-1.0, 1.0) and all(abs(pkg.dequantize(*pkg.quantize(u, v, b), b)[0] - u) <= 1.0 / ((1 << b) - 1) + 1e-12 and abs(pkg.dequantize(*pkg.quantize(u, v, b), b)[1] - v) <= 1.0 / ((1 << b) - 1) + 1e-12 for u, v in QS for b in (2, 8, 16))),
    ("网格精确互逆", lambda: grid_ok(2) and grid_ok(4) and grid_ok(8)),
    ("位宽越高越准", lambda: all(angle(pkg.snap(n, 12), n) <= angle(pkg.snap(n, 8), n) for n in NS) and all(angle(pkg.snap(n, 8), n) <= 2.0 for n in NS)),
    ("非法位宽", lambda: raises(ValueError, "位宽", lambda: pkg.quantize(0.0, 0.0, 1)) and raises(ValueError, "位宽", lambda: pkg.dequantize(0, 0, 17)) and raises(ValueError, "位宽", lambda: pkg.snap((0.0, 0.0, 1.0), 256))),
    ("维度零向量非有限", lambda: raises(ValueError, "维度", lambda: pkg.encode((0.0, 0.0))) and raises(ValueError, "零向量", lambda: pkg.encode((0.0, 0.0, 0.0))) and raises(ValueError, "非有限", lambda: pkg.encode((0.0, 0.0, float("nan"))))),
    ("分量与索引类型", lambda: raises(TypeError, "分量", lambda: pkg.encode((0.0, 0.0, "1"))) and raises(TypeError, "分量", lambda: pkg.quantize("0", 0.0, 8)) and raises(TypeError, "索引类型", lambda: pkg.dequantize(0.5, 0, 8))),
    ("索引范围", lambda: raises(IndexError, "索引范围", lambda: pkg.dequantize(-1, 0, 8)) and raises(IndexError, "索引范围", lambda: pkg.dequantize(0, 300, 8))),
    ("格元枚举一致", lambda: index_matches(4) and index_matches(1)),
    ("格元粒度与访问计数", lambda: index_granularity() and index_stats()),
    ("索引参数非法", lambda: raises(ValueError, "位宽", lambda: pkg.NormalIndex(1)) and raises(ValueError, "格数", lambda: pkg.NormalIndex(8, 0)) and raises(ValueError, "格数", lambda: pkg.NormalIndex(8, 17)) and raises(ValueError, "维度", lambda: pkg.NormalIndex(8).add((0.0, 0.0))) and raises(TypeError, "分量", lambda: pkg.NormalIndex(8).add((0.0, 0.0, "1")))),
    ("性能门槛", lambda: index_perf()),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True

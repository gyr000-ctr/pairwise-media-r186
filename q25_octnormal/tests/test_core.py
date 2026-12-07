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


NS = [(0.0, 0.0, 1.0), (0.0, 0.0, -1.0), (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0),
      (0.0, 1.0, 0.0), (0.0, -1.0, 0.0), (0.6, 0.0, 0.8), (-0.36, 0.48, -0.8),
      (0.2672612419124244, 0.5345224838248488, 0.8017837257372732)]
QS = [(-1.0, 1.0), (0.0, 0.0), (0.37, -0.62), (0.999, -0.001), (-0.5, -0.5)]


CASES = [
    ("正 z 轴", lambda: close(pkg.encode((0.0, 0.0, 1.0)), (0.0, 0.0)) and close(pkg.decode(0.0, 0.0), (0.0, 0.0, 1.0))),
    ("负 z 轴与外圈", lambda: close(pkg.decode(*pkg.encode((0.0, 0.0, -1.0))), (0.0, 0.0, -1.0)) and abs(pkg.encode((0.0, 0.0, -1.0))[0]) + abs(pkg.encode((0.0, 0.0, -1.0))[1]) >= 1.0 - 1e-12),
    ("六轴往返", lambda: all(close(pkg.decode(*pkg.encode(n)), n, 1e-12) for n in NS[:6])),
    ("编码半平面互斥", lambda: all(((n[2] >= 0.0) == (abs(pkg.encode(n)[0]) + abs(pkg.encode(n)[1]) <= 1.0 + 1e-12)) for n in NS)),
    ("往返角度上界", lambda: all(angle(pkg.decode(*pkg.encode(n)), n) <= 1e-6 for n in NS)),
    ("非单位先归一化", lambda: close(pkg.encode((0.0, 0.0, 5.0)), (0.0, 0.0)) and close(pkg.decode(*pkg.encode((0.0, 0.0, -5.0))), (0.0, 0.0, -1.0))),
    ("量化端点精确", lambda: pkg.quantize(-1.0, 1.0, 8) == (0, 255) and pkg.dequantize(0, 255, 8) == (-1.0, 1.0)),
    ("网格精确互逆", lambda: grid_ok(2) and grid_ok(4) and grid_ok(8)),
    ("反量化误差上界", lambda: all(abs(pkg.dequantize(*pkg.quantize(u, v, b), b)[0] - u) <= 1.0 / ((1 << b) - 1) + 1e-12 and abs(pkg.dequantize(*pkg.quantize(u, v, b), b)[1] - v) <= 1.0 / ((1 << b) - 1) + 1e-12 for u, v in QS for b in (2, 8, 16))),
    ("位宽越高越准", lambda: all(angle(pkg.snap(n, 12), n) <= angle(pkg.snap(n, 8), n) for n in NS)),
    ("八位夹角不超两度", lambda: all(angle(pkg.snap(n, 8), n) <= 2.0 for n in NS)),
    ("非法位宽", lambda: raises(ValueError, "位宽", lambda: pkg.quantize(0.0, 0.0, 1)) and raises(ValueError, "位宽", lambda: pkg.dequantize(0, 0, 17)) and raises(ValueError, "位宽", lambda: pkg.snap((0.0, 0.0, 1.0), 256))),
    ("维度零向量非有限", lambda: raises(ValueError, "维度", lambda: pkg.encode((0.0, 0.0))) and raises(ValueError, "零向量", lambda: pkg.encode((0.0, 0.0, 0.0))) and raises(ValueError, "非有限", lambda: pkg.encode((0.0, 0.0, float("nan"))))),
    ("分量与索引类型", lambda: raises(TypeError, "分量", lambda: pkg.encode((0.0, 0.0, "1"))) and raises(TypeError, "分量", lambda: pkg.quantize("0", 0.0, 8)) and raises(TypeError, "索引类型", lambda: pkg.dequantize(0.5, 0, 8))),
    ("索引范围", lambda: raises(IndexError, "索引范围", lambda: pkg.dequantize(-1, 0, 8)) and raises(IndexError, "索引范围", lambda: pkg.dequantize(0, 300, 8))),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True

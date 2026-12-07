import math
import time

import pytest

import q25_medcut as pkg


def raises(exc, prefix, fn):
    try:
        fn()
    except exc as e:
        return str(e).startswith(prefix)
    except Exception:
        return False
    return False


def error_matches(px, pal):
    q = pkg.quantize(px, pal)
    return pkg.max_error(px, pal) == max(
        (max(abs(px[i][c] - pal[j][c]) for c in range(3)) for i, j in enumerate(q)), default=0)


def med_stats():
    px = GRAD
    m = pkg.MedianCut(px)
    pal = m.build(4)
    ok = pal == pkg.palette(px, 4) and m.split_count() == 3 and 1 <= m.resorts() <= 3
    one = pkg.MedianCut(px)
    ok = ok and one.build(1) == pkg.palette(px, 1) and one.split_count() == 0 and one.resorts() == 0
    return ok


def med_lazy():
    px = MIX
    m = pkg.MedianCut(px)
    ok = True
    last = 0
    for k in (2, 5, 9):
        pal = m.build(k)
        ok = ok and pal == pkg.palette(px, k) and len(pal) == k
        ok = ok and m.split_count() == k - 1 and m.resorts() <= m.split_count()
        ok = ok and m.resorts() >= last
        last = m.resorts()
    m.reset_stats()
    return ok and m.resorts() == 0 and m.split_count() == 0


def med_perf():
    px = big_pixels(20000)
    t0 = time.perf_counter()
    pal = pkg.palette(px, 512)
    dt = time.perf_counter() - t0
    return (dt < 0.4 and len(pal) == 512 and pkg.max_error(px[:120], pal) <= 128
            and all(type(c) is int and 0 <= c <= 255 for q in pal for c in q))


TWO = [(0, 0, 0), (1, 1, 1), (250, 250, 250), (255, 255, 255)]
GRAD = [(i, i, i) for i in range(0, 256, 25)]
MIX = [(i, 255 - i, (i * 5) % 256) for i in range(0, 256, 11)]


def big_pixels(n):
    out = []
    for i in range(n):
        out.append(((i * 37 + 11) & 255, (i * 91 + 7) & 255, (i * 53 + 29) & 255))
    return out


CASES = [
    ("k 为一与两类分开", lambda: pkg.palette([(0, 0, 0), (1, 1, 1)], 1) == [(1, 1, 1)] and pkg.palette([(0, 0, 0), (2, 2, 2)], 1) == [(1, 1, 1)] and pkg.palette([(1, 2, 3)], 1) == [(1, 2, 3)] and sorted(pkg.palette(TWO, 2)) == [(1, 1, 1), (253, 253, 253)]),
    ("返回个数与 k 超额", lambda: len(pkg.palette(GRAD, 4)) == 4 and len(set(pkg.palette(GRAD, 4))) == 4 and len(pkg.palette(TWO, 9)) == len(set(TWO)) and pkg.palette(TWO, 9) == pkg.palette(TWO, 9)),
    ("确定且与输入序无关", lambda: pkg.palette(GRAD, 4) == pkg.palette(GRAD, 4) and pkg.palette(list(reversed(GRAD)), 4) == pkg.palette(GRAD, 4) and pkg.palette(MIX, 5) == pkg.palette(list(reversed(MIX)), 5)),
    ("元素是整数三元组", lambda: all(type(c) is int and not isinstance(c, bool) and 0 <= c <= 255 for p in pkg.palette(GRAD, 4) for c in p) and all(len(p) == 3 for p in pkg.palette(GRAD, 4))),
    ("最近色映射", lambda: pkg.quantize([(0, 0, 0), (255, 255, 255)], [(0, 0, 0), (255, 255, 255)]) == [0, 1] and pkg.quantize([(10, 10, 10)], [(0, 0, 0), (20, 20, 20)]) == [0]),
    ("并列取小索引", lambda: pkg.quantize([(1, 1, 1)], [(0, 0, 0), (2, 2, 2)]) == [0] and pkg.quantize([(3, 3, 3)], [(2, 2, 2), (4, 4, 4)]) == [0] and pkg.quantize([(5, 5, 5)], [(4, 4, 4), (6, 6, 6)]) == [0]),
    ("误差与映射同源", lambda: error_matches(GRAD, pkg.palette(GRAD, 4)) and error_matches([(0, 0, 0), (255, 255, 255)], [(0, 0, 0), (255, 255, 255)]) and pkg.max_error(GRAD, pkg.palette(GRAD, 4)) <= 32),
    ("精确调色板零误差", lambda: pkg.max_error([(0, 0, 0), (255, 255, 255)], [(0, 0, 0), (255, 255, 255)]) == 0 and pkg.max_error([(1, 2, 3)], [(1, 2, 3)]) == 0),
    ("空图像与像素结构", lambda: raises(ValueError, "空图像", lambda: pkg.palette([], 2)) and raises(ValueError, "空图像", lambda: pkg.quantize([], [(0, 0, 0)])) and raises(TypeError, "像素", lambda: pkg.palette([(1, 2)], 1))),
    ("通道类型与范围", lambda: raises(TypeError, "通道类型", lambda: pkg.palette([(0, 1.0, 2)], 1)) and raises(TypeError, "通道类型", lambda: pkg.palette([(0, True, 2)], 1)) and raises(ValueError, "通道范围", lambda: pkg.palette([(256, 0, 0)], 1)) and raises(ValueError, "通道范围", lambda: pkg.palette([(0, -1, 0)], 1))),
    ("k 与调色板非法", lambda: raises(ValueError, "k", lambda: pkg.palette(GRAD, 0)) and raises(TypeError, "k 类型", lambda: pkg.palette(GRAD, True)) and raises(ValueError, "调色板", lambda: pkg.quantize(GRAD, [])) and raises(TypeError, "调色板项", lambda: pkg.max_error(GRAD, [(0, 0)])) and raises(TypeError, "调色板项类型", lambda: pkg.max_error(GRAD, [(0, 1.5, 2)]))),
    ("切分计数与重排上界", lambda: med_stats()),
    ("只重排被切盒子", lambda: med_lazy()),
    ("索引类错误路径", lambda: raises(ValueError, "空图像", lambda: pkg.MedianCut([])) and raises(TypeError, "通道类型", lambda: pkg.MedianCut([(0, 1.0, 2)])) and raises(ValueError, "通道范围", lambda: pkg.MedianCut([(0, 256, 2)])) and raises(ValueError, "k", lambda: pkg.MedianCut(GRAD).build(0)) and raises(TypeError, "k 类型", lambda: pkg.MedianCut(GRAD).build(True))),
    ("性能门槛", lambda: med_perf()),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True

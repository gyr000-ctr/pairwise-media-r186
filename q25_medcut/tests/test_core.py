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


TWO = [(0, 0, 0), (1, 1, 1), (250, 250, 250), (255, 255, 255)]
GRAD = [(i, i, i) for i in range(0, 256, 25)]


CASES = [
    ("k 为一取均值进位", lambda: pkg.palette([(0, 0, 0), (1, 1, 1)], 1) == [(1, 1, 1)] and pkg.palette([(0, 0, 0), (2, 2, 2)], 1) == [(1, 1, 1)] and pkg.palette([(1, 2, 3)], 1) == [(1, 2, 3)]),
    ("两类分开精确调色板", lambda: sorted(pkg.palette(TWO, 2)) == [(1, 1, 1), (253, 253, 253)]),
    ("返回 k 个且互不相同", lambda: len(pkg.palette(GRAD, 4)) == 4 and len(set(pkg.palette(GRAD, 4))) == 4),
    ("k 大于颜色数", lambda: len(pkg.palette(TWO, 9)) == len(set(TWO)) and pkg.palette(TWO, 9) == pkg.palette(TWO, 9)),
    ("调色板确定且与输入序无关", lambda: pkg.palette(GRAD, 4) == pkg.palette(GRAD, 4) and pkg.palette(list(reversed(GRAD)), 4) == pkg.palette(GRAD, 4)),
    ("调色板元素是整数三元组", lambda: all(type(c) is int and not isinstance(c, bool) and 0 <= c <= 255 for p in pkg.palette(GRAD, 4) for c in p) and all(len(p) == 3 for p in pkg.palette(GRAD, 4))),
    ("最近色映射", lambda: pkg.quantize([(0, 0, 0), (255, 255, 255)], [(0, 0, 0), (255, 255, 255)]) == [0, 1] and pkg.quantize([(10, 10, 10)], [(0, 0, 0), (20, 20, 20)]) == [0]),
    ("并列取小索引", lambda: pkg.quantize([(1, 1, 1)], [(0, 0, 0), (2, 2, 2)]) == [0] and pkg.quantize([(3, 3, 3)], [(2, 2, 2), (4, 4, 4)]) == [0] and pkg.quantize([(5, 5, 5)], [(4, 4, 4), (6, 6, 6)]) == [0]),
    ("误差与映射同源", lambda: error_matches(GRAD, pkg.palette(GRAD, 4)) and error_matches([(0, 0, 0), (255, 255, 255)], [(0, 0, 0), (255, 255, 255)])),
    ("量化误差上界", lambda: pkg.max_error(GRAD, pkg.palette(GRAD, 4)) <= 32 and pkg.max_error(GRAD, pkg.palette(GRAD, 4)) >= 0),
    ("精确调色板零误差", lambda: pkg.max_error([(0, 0, 0), (255, 255, 255)], [(0, 0, 0), (255, 255, 255)]) == 0 and pkg.max_error([(1, 2, 3)], [(1, 2, 3)]) == 0),
    ("空图像", lambda: raises(ValueError, "空图像", lambda: pkg.palette([], 2)) and raises(ValueError, "空图像", lambda: pkg.quantize([], [(0, 0, 0)]))),
    ("像素结构与通道类型", lambda: raises(TypeError, "像素", lambda: pkg.palette([(1, 2)], 1)) and raises(TypeError, "通道类型", lambda: pkg.palette([(0, 1.0, 2)], 1)) and raises(TypeError, "通道类型", lambda: pkg.palette([(0, True, 2)], 1))),
    ("通道范围与 k 非法", lambda: raises(ValueError, "通道范围", lambda: pkg.palette([(256, 0, 0)], 1)) and raises(ValueError, "通道范围", lambda: pkg.palette([(0, -1, 0)], 1)) and raises(ValueError, "k", lambda: pkg.palette(GRAD, 0)) and raises(TypeError, "k 类型", lambda: pkg.palette(GRAD, True))),
    ("空调色板与调色板项", lambda: raises(ValueError, "调色板", lambda: pkg.quantize(GRAD, [])) and raises(TypeError, "调色板项", lambda: pkg.max_error(GRAD, [(0, 0)])) and raises(TypeError, "调色板项类型", lambda: pkg.max_error(GRAD, [(0, 1.5, 2)]))),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True

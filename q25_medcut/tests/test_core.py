import math
import time

import pytest

import q25_medcut as pkg


def bad(fn):
    try:
        fn()
    except ValueError:
        return True
    return False


TWO = [(0, 0, 0), (1, 1, 1), (250, 250, 250), (255, 255, 255)]
GRAD = [(i, i, i) for i in range(0, 256, 25)]


CASES = [
    ("k 为 1 取均值", lambda: pkg.palette([(0, 0, 0), (2, 2, 2)], 1) == [(1, 1, 1)]),
    ("两类分开", lambda: sorted(pkg.palette(TWO, 2)) == [(0, 0, 0), (252, 252, 252)]),
    ("返回 k 个", lambda: len(pkg.palette(GRAD, 4)) == 4),
    ("k 大于颜色数", lambda: len(pkg.palette(TWO, 9)) == len(set(TWO))),
    ("映射长度", lambda: len(pkg.quantize(GRAD, pkg.palette(GRAD, 3))) == len(GRAD)),
    ("最近色映射", lambda: pkg.quantize([(0, 0, 0), (255, 255, 255)], [(0, 0, 0), (255, 255, 255)]) == [0, 1]),
    ("并列取小索引", lambda: pkg.quantize([(1, 1, 1)], [(0, 0, 0), (2, 2, 2)]) == [0]),
    ("精确调色板零误差", lambda: pkg.max_error([(0, 0, 0), (255, 255, 255)], [(0, 0, 0), (255, 255, 255)]) == 0),
    ("量化误差上界", lambda: pkg.max_error(GRAD, pkg.palette(GRAD, 4)) <= 32),
    ("空图像", lambda: bad(lambda: pkg.palette([], 2))),
    ("k 非法", lambda: bad(lambda: pkg.palette(GRAD, 0)) and bad(lambda: pkg.palette(GRAD, -1))),
    ("通道越界", lambda: bad(lambda: pkg.palette([(256, 0, 0)], 1)) and bad(lambda: pkg.palette([(0, -1, 0)], 1))),
    ("像素长度", lambda: bad(lambda: pkg.palette([(1, 2)], 1))),
    ("空调色板", lambda: bad(lambda: pkg.quantize(GRAD, []))),
    ("单像素", lambda: pkg.palette([(7, 8, 9)], 3) == [(7, 8, 9)]),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True

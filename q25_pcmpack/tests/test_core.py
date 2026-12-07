import math
import time

import pytest

import q25_pcmpack as pkg


def bad(fn):
    try:
        fn()
    except ValueError:
        return True
    return False


L = [1, -2, 3]
R = [4, -5, 6]


CASES = [
    ("双声道交错", lambda: pkg.interleave([L, R]) == [1, 4, -2, -5, 3, 6]),
    ("三声道交错", lambda: pkg.interleave([[1, 2], [3, 4], [5, 6]]) == [1, 3, 5, 2, 4, 6]),
    ("解交错还原", lambda: pkg.deinterleave(pkg.interleave([L, R]), 2) == [L, R]),
    ("声道长度不一致", lambda: bad(lambda: pkg.interleave([[1, 2], [3]]))),
    ("空输入", lambda: pkg.interleave([[], []]) == [] and pkg.deinterleave([], 2) == [[], []]),
    ("16 位小端", lambda: pkg.pack([1, -1], 16, "le") == b"\x01\x00\xff\xff"),
    ("16 位大端", lambda: pkg.pack([1, -1], 16, "be") == b"\x00\x01\xff\xff"),
    ("24 位打包", lambda: pkg.pack([-2], 24, "le") == b"\xfe\xff\xff"),
    ("打包解包往返", lambda: all(pkg.unpack(pkg.pack(seq, b, e), b, e) == seq for seq in ([0], [-1, 1], [-128, 127]) for b in (8, 16, 24, 32) for e in ("le", "be"))),
    ("样本越界", lambda: bad(lambda: pkg.pack([128], 8)) and bad(lambda: pkg.pack([-129], 8))),
    ("非法位深与字节序", lambda: bad(lambda: pkg.pack([0], 12)) and bad(lambda: pkg.unpack(b"", 12)) and bad(lambda: pkg.pack([0], 16, "mix"))),
    ("升位缩放", lambda: pkg.rescale([1, -1, 127], 8, 16) == [256, -256, 32512]),
    ("降位缩放", lambda: pkg.rescale([256, -256, 32767], 16, 8) == [1, -1, 127]),
    ("缩放钳制", lambda: pkg.rescale([32767], 16, 8) == [127] and pkg.rescale([-32768], 16, 8) == [-128]),
    ("解交错非法", lambda: bad(lambda: pkg.deinterleave([1, 2, 3], 2)) and bad(lambda: pkg.deinterleave([1], 0))),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True

import math
import time

import pytest

import q25_pcmpack as pkg


def raises(exc, prefix, fn):
    try:
        fn()
    except exc as e:
        return str(e).startswith(prefix)
    except Exception:
        return False
    return False


def canon(seq, bits, endian):
    n = bits // 8
    order = "little" if endian == "le" else "big"
    return b"".join(int(v).to_bytes(n, order, signed=True) for v in seq)


def keeps(channels, count):
    before = [list(ch) for ch in channels]
    pkg.deinterleave(pkg.interleave(channels), count)
    return [list(ch) for ch in channels] == before


L = [1, -2, 3]
R = [4, -5, 6]
S8 = [-128, -1, 0, 1, 127]


CASES = [
    ("交错与解交错互逆", lambda: pkg.interleave([L, R]) == [1, 4, -2, -5, 3, 6] and pkg.deinterleave(pkg.interleave([L, R]), 2) == [L, R]),
    ("三声道与空输入", lambda: pkg.interleave([[1, 2], [3, 4], [5, 6]]) == [1, 3, 5, 2, 4, 6] and pkg.interleave([[], []]) == [] and pkg.deinterleave([], 2) == [[], []]),
    ("往返不得改动入参", lambda: keeps([L, R], 2) and keeps([[1, 2, 3], [4, 5, 6], [7, 8, 9]], 3)),
    ("16 位小端逐字节", lambda: pkg.pack([1, -1], 16, "le") == b"\x01\x00\xff\xff" and pkg.pack([-32768], 16, "le") == b"\x00\x80"),
    ("16 位大端逐字节", lambda: pkg.pack([1, -1], 16, "be") == b"\x00\x01\xff\xff" and pkg.pack([-32768], 16, "be") == b"\x80\x00"),
    ("24 位两端逐字节", lambda: pkg.pack([-2], 24, "le") == b"\xfe\xff\xff" and pkg.pack([-2], 24, "be") == b"\xff\xff\xfe"),
    ("补码公式逐字节一致", lambda: all(pkg.pack(seq, b, e) == canon(seq, b, e) for seq in ([0], [-1, 1], S8) for b in (8, 16, 24, 32) for e in ("le", "be"))),
    ("往返与长度复合", lambda: all(pkg.unpack(pkg.pack(seq, b, e), b, e) == seq and len(pkg.pack(seq, b, e)) == len(seq) * (b // 8) for seq in ([0], [-1, 1], S8) for b in (8, 16, 24, 32) for e in ("le", "be"))),
    ("升位精确左移", lambda: pkg.rescale([1, -1, 127, -128], 8, 16) == [256, -256, 32512, -32768] and pkg.rescale([1, -1], 16, 32) == [65536, -65536]),
    ("降位算术右移", lambda: pkg.rescale([256, -256, 32767, -32768], 16, 8) == [1, -1, 127, -128] and pkg.rescale([3, -3], 8, 8) == [3, -3]),
    ("升位再降位还原", lambda: all(pkg.rescale(pkg.rescale(seq, 8, 16), 16, 8) == seq for seq in (S8, [0], [-1, 1]))),
    ("非法位深与字节序", lambda: raises(ValueError, "位深", lambda: pkg.pack([0], 12)) and raises(ValueError, "位深", lambda: pkg.unpack(b"", 12)) and raises(TypeError, "字节序", lambda: pkg.pack([0], 16, "mix"))),
    ("样本越界与样本类型", lambda: raises(OverflowError, "样本越界", lambda: pkg.pack([128], 8)) and raises(OverflowError, "样本越界", lambda: pkg.pack([-129], 8)) and raises(TypeError, "样本类型", lambda: pkg.pack([True], 8)) and raises(TypeError, "样本类型", lambda: pkg.pack([1.5], 8))),
    ("声道数与声道长度", lambda: raises(ValueError, "声道数", lambda: pkg.deinterleave([], 0)) and raises(ValueError, "声道数", lambda: pkg.interleave([])) and raises(ValueError, "声道长度", lambda: pkg.interleave([[1, 2], [3]]))),
    ("边界组合", lambda: pkg.interleave([[7]]) == [7] and pkg.deinterleave([7], 1) == [[7]] and pkg.unpack(pkg.pack([-128, 127], 8), 8) == [-128, 127] and pkg.rescale([-8388608, 8388607], 24, 32) == [-2147483648, 2147483392]),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True

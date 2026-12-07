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


def ring_isolated():
    r = pkg.PcmRing(3, 192)
    r.write(1, list(range(200)))
    snap = r.snapshot()
    return (snap[0] == [] and snap[2] == [] and len(snap[1]) == 192
            and snap[1][-1] == 199 and r.dirty_blocks() == 3)


def ring_same(pieces):
    a = pkg.PcmRing(2, 256)
    a.write(0, list(range(300)))
    a.write(1, [-i for i in range(300)])
    b = pkg.PcmRing(2, 256)
    for i in range(0, 300, pieces):
        chunk = list(range(i, min(i + pieces, 300)))
        b.write(0, chunk)
        b.write(1, [-j for j in chunk])
    return a.snapshot() == b.snapshot() and a.dirty_blocks() == b.dirty_blocks()


def ring_dirty():
    r = pkg.PcmRing(1, 128)
    r.write(0, [1])
    ok = r.dirty_blocks() == 1
    r.write(0, [2] * 63)
    ok = ok and r.dirty_blocks() == 1
    r.write(0, [3])
    ok = ok and r.dirty_blocks() == 2
    r.reset_stats()
    ok = ok and r.dirty_blocks() == 0
    r.write(0, [4] * 128)
    return ok and r.dirty_blocks() == 2


def ring_perf():
    r = pkg.PcmRing(4, 4096)
    t0 = time.perf_counter()
    for i in range(200000):
        r.write(i & 3, (i,))
    dt = time.perf_counter() - t0
    snap = r.snapshot()
    return (dt < 0.4 and r.dirty_blocks() == 4 * 64
            and all(len(s) == 4096 for s in snap) and snap[0][-1] == 199996)


L = [1, -2, 3]
R = [4, -5, 6]
S8 = [-128, -1, 0, 1, 127]


CASES = [
    ("交错与解交错互逆", lambda: pkg.interleave([L, R]) == [1, 4, -2, -5, 3, 6] and pkg.deinterleave(pkg.interleave([L, R]), 2) == [L, R] and pkg.interleave([[1, 2], [3, 4], [5, 6]]) == [1, 3, 5, 2, 4, 6]),
    ("空输入与入参不变", lambda: pkg.interleave([[], []]) == [] and pkg.deinterleave([], 2) == [[], []] and keeps([L, R], 2) and keeps([[1, 2, 3], [4, 5, 6], [7, 8, 9]], 3)),
    ("16 位两端逐字节", lambda: pkg.pack([1, -1], 16, "le") == b"\x01\x00\xff\xff" and pkg.pack([-32768], 16, "le") == b"\x00\x80" and pkg.pack([1, -1], 16, "be") == b"\x00\x01\xff\xff" and pkg.pack([-32768], 16, "be") == b"\x80\x00"),
    ("24 位与 8 位极值", lambda: pkg.pack([-2], 24, "le") == b"\xfe\xff\xff" and pkg.pack([-2], 24, "be") == b"\xff\xff\xfe" and pkg.pack([-8388608], 24, "le") == b"\x00\x00\x80" and pkg.pack([8388607], 24, "be") == b"\x7f\xff\xff" and pkg.pack([-128, 127], 8, "le") == b"\x80\x7f"),
    ("补码公式逐字节一致", lambda: all(pkg.pack(seq, b, e) == canon(seq, b, e) for seq in ([0], [-1, 1], S8) for b in (8, 16, 24, 32) for e in ("le", "be"))),
    ("往返与长度复合", lambda: all(pkg.unpack(pkg.pack(seq, b, e), b, e) == seq and len(pkg.pack(seq, b, e)) == len(seq) * (b // 8) for seq in ([0], [-1, 1], S8) for b in (8, 16, 24, 32) for e in ("le", "be"))),
    ("升位精确左移", lambda: pkg.rescale([1, -1, 127, -128], 8, 16) == [256, -256, 32512, -32768] and pkg.rescale([1, -1], 16, 32) == [65536, -65536] and pkg.rescale([-8388608, 8388607], 24, 32) == [-2147483648, 2147483392]),
    ("降位右移与还原", lambda: pkg.rescale([256, -256, 32767, -32768], 16, 8) == [1, -1, 127, -128] and pkg.rescale([3, -3], 8, 8) == [3, -3] and all(pkg.rescale(pkg.rescale(seq, 8, 16), 16, 8) == seq for seq in (S8, [0], [-1, 1]))),
    ("非法位深与字节序", lambda: raises(ValueError, "位深", lambda: pkg.pack([0], 12)) and raises(ValueError, "位深", lambda: pkg.unpack(b"", 12)) and raises(TypeError, "字节序", lambda: pkg.pack([0], 16, "mix"))),
    ("样本越界与样本类型", lambda: raises(OverflowError, "样本越界", lambda: pkg.pack([128], 8)) and raises(OverflowError, "样本越界", lambda: pkg.pack([-129], 8)) and raises(TypeError, "样本类型", lambda: pkg.pack([True], 8)) and raises(TypeError, "样本类型", lambda: pkg.pack([1.5], 8))),
    ("声道数与声道长度", lambda: raises(ValueError, "声道数", lambda: pkg.deinterleave([], 0)) and raises(ValueError, "声道数", lambda: pkg.interleave([])) and raises(ValueError, "声道长度", lambda: pkg.interleave([[1, 2], [3]])) and pkg.deinterleave([7], 1) == [[7]]),
    ("环缓冲隔离与错误", lambda: ring_isolated() and raises(ValueError, "声道数", lambda: pkg.PcmRing(0, 128)) and raises(ValueError, "容量", lambda: pkg.PcmRing(1, 100)) and raises(IndexError, "声道索引", lambda: pkg.PcmRing(2, 128).write(2, [1])) and raises(TypeError, "样本类型", lambda: pkg.PcmRing(1, 128).write(0, [1.5]))),
    ("增量写逐样本一致", lambda: ring_same(7) and ring_same(1) and ring_same(64)),
    ("脏块计数与重置", lambda: ring_dirty() and ring_dirty()),
    ("性能门槛", lambda: ring_perf()),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True

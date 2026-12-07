import math
import time

import pytest

import q25_pcgstream as pkg


def raises(exc, prefix, fn):
    try:
        fn()
    except exc as e:
        return str(e).startswith(prefix)
    except Exception:
        return False
    return False


def seq(r, stream, n):
    return [r.next_u32(stream) for _ in range(n)]


def chain(r, n):
    out = []
    cur = 0
    for _ in range(n):
        cur = r.split(cur)
        out.append(cur)
    return out


def interleaved(r):
    got = {0: [], 1: []}
    for s in (0, 1, 0, 1, 0):
        got[s].append(r.next_u32(s))
    return got


def fork_keeps_state(a, b, stream, n):
    b.fork(n)
    return seq(a, stream, 4) == seq(b, stream, 4)


def split_keeps_state(a, b, stream):
    for s in range(20):
        b.split(s)
    return seq(a, stream, 4) == seq(b, stream, 4)


def reset_replays(r, stream):
    first = seq(r, stream, 4)
    r.reset(stream)
    return seq(r, stream, 4) == first


def reset_isolated(a, b, stream, other, k):
    first = a.next_u32(stream)
    for _ in range(k):
        a.next_u32(other)
    a.reset(stream)
    return a.next_u32(stream) == first and a.next_u32(other) == seq(b, other, k + 1)[k]


CASES = [
    ("同种子同序列", lambda: seq(pkg.PcgStreams(42), 0, 5) == seq(pkg.PcgStreams(42), 0, 5) and all(0 <= v < 2 ** 32 for v in seq(pkg.PcgStreams(42), 0, 5))),
    ("不同流不同序列", lambda: seq(pkg.PcgStreams(42), 0, 8) != seq(pkg.PcgStreams(42), 1, 8) and seq(pkg.PcgStreams(0), 3, 8) != seq(pkg.PcgStreams(0), 4, 8)),
    ("不同种子不同序列", lambda: seq(pkg.PcgStreams(1), 0, 5) != seq(pkg.PcgStreams(2), 0, 5) and seq(pkg.PcgStreams(0), 0, 5) != seq(pkg.PcgStreams(1), 0, 5)),
    ("流之间互不影响", lambda: interleaved(pkg.PcgStreams(9)) == {0: seq(pkg.PcgStreams(9), 0, 3), 1: seq(pkg.PcgStreams(9), 1, 2)}),
    ("输出是 32 位整数", lambda: all(type(v) is int and 0 <= v < 2 ** 32 for v in seq(pkg.PcgStreams(3), 0, 200))),
    ("一千个不重复", lambda: len(set(seq(pkg.PcgStreams(11), 2, 1000))) == 1000 and len(seq(pkg.PcgStreams(11), 2, 1000)) == 1000),
    ("拆流公式可复算", lambda: all(pkg.PcgStreams(5).split(s) == (s * 1103515245 + 12345) % (2 ** 31) for s in (0, 1, 2, 12345, 2 ** 31 - 1))),
    ("分叉等于拆流链", lambda: pkg.PcgStreams(5).fork(10) == chain(pkg.PcgStreams(5), 10) and len(chain(pkg.PcgStreams(5), 10)) == 10),
    ("派生与拆流无副作用", lambda: fork_keeps_state(pkg.PcgStreams(7), pkg.PcgStreams(7), 3, 6) and split_keeps_state(pkg.PcgStreams(7), pkg.PcgStreams(7), 3)),
    ("重置可重放", lambda: reset_replays(pkg.PcgStreams(13), 0) and reset_replays(pkg.PcgStreams(13), 4)),
    ("重置只回卷该流", lambda: reset_isolated(pkg.PcgStreams(9), pkg.PcgStreams(9), 0, 1, 2)),
    ("派生零个", lambda: pkg.PcgStreams(5).fork(0) == [] and fork_keeps_state(pkg.PcgStreams(5), pkg.PcgStreams(5), 0, 0)),
    ("种子为零与大流编号", lambda: len(seq(pkg.PcgStreams(0), 0, 4)) == 4 and len(set(seq(pkg.PcgStreams(0), 0, 4))) == 4 and len(set(seq(pkg.PcgStreams(1), 10 ** 6, 4))) == 4),
    ("非法种子", lambda: raises(ValueError, "种子", lambda: pkg.PcgStreams(-1)) and raises(TypeError, "种子类型", lambda: pkg.PcgStreams(True)) and raises(TypeError, "种子类型", lambda: pkg.PcgStreams(3.5))),
    ("非法流编号与未开始", lambda: raises(ValueError, "流编号", lambda: pkg.PcgStreams(1).next_u32(-1)) and raises(TypeError, "流编号类型", lambda: pkg.PcgStreams(1).next_u32("0")) and raises(ValueError, "派生个数", lambda: pkg.PcgStreams(1).fork(-2)) and raises(LookupError, "未开始", lambda: pkg.PcgStreams(1).reset(7))),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True

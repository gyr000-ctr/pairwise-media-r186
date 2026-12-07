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


def adv_exact():
    r = pkg.PcgStreams(42)
    seq(r, 0, 37)
    seq(r, 1, 11)
    return (r.advances(0) == 37 and r.advances(1) == 11
            and r.advances(2) == 0 and r.advances(0) == 37)


def jump_matches(n):
    a = pkg.PcgStreams(97)
    b = pkg.PcgStreams(97)
    a.jump(0, n)
    tail = seq(b, 0, n + 3)[n:]
    return a.advances(0) == n and seq(a, 0, 3) == tail


def jump_isolated():
    a = pkg.PcgStreams(21)
    b = pkg.PcgStreams(21)
    a.next_u32(1)
    a.jump(0, 10 ** 6)
    return a.next_u32(1) == seq(b, 1, 2)[1] and a.advances(1) == 2


def jump_adds():
    a = pkg.PcgStreams(11)
    b = pkg.PcgStreams(11)
    a.jump(2, 2 ** 40 + 12345)
    a.jump(2, 7)
    b.jump(2, 2 ** 40 + 12352)
    return (a.advances(2) == b.advances(2) == 2 ** 40 + 12352
            and seq(a, 2, 3) == seq(b, 2, 3))


def jump_adv():
    r = pkg.PcgStreams(31)
    ok = r.advances(0) == 0 and r.ops() == 0
    r.jump(0, 5)
    ok = ok and r.advances(0) == 5 and r.ops() > 0
    r.jump(0, 0)
    ok = ok and r.advances(0) == 5 and r.ops() == 0
    r.next_u32(0)
    ok = ok and r.advances(0) == 6
    r.jump(0, 7)
    ok = ok and r.advances(0) == 13
    r.reset(0)
    ok = ok and r.advances(0) == 0
    r.jump(0, 4)
    return ok and seq(r, 0, 2) == seq(pkg.PcgStreams(31), 0, 6)[4:]


def jump_ops_bound():
    ok = True
    for n in (1, 2, 3, 10, 1024, 2 ** 40, 3 ** 20):
        r = pkg.PcgStreams(5)
        r.jump(0, n)
        ok = ok and r.ops() <= 64 * (math.log2(n) + 1)
    return ok


def jump_perf():
    r = pkg.PcgStreams(20261207)
    t0 = time.perf_counter()
    for i in range(2000):
        r.jump(i & 3, (1 << 40) + i * 7919)
    dt = time.perf_counter() - t0
    return (dt < 0.4 and r.ops() > 0
            and sum(r.advances(s) for s in range(4))
            == 2000 * (1 << 40) + 7919 * sum(range(2000)))


CASES = [
    ("同种子同序列", lambda: seq(pkg.PcgStreams(42), 0, 5) == seq(pkg.PcgStreams(42), 0, 5) and all(type(v) is int and 0 <= v < 2 ** 32 for v in seq(pkg.PcgStreams(42), 0, 200)) and len(set(seq(pkg.PcgStreams(11), 2, 1000))) == 1000),
    ("不同流与不同种子", lambda: seq(pkg.PcgStreams(42), 0, 8) != seq(pkg.PcgStreams(42), 1, 8) and seq(pkg.PcgStreams(0), 3, 8) != seq(pkg.PcgStreams(0), 4, 8) and seq(pkg.PcgStreams(1), 0, 5) != seq(pkg.PcgStreams(2), 0, 5)),
    ("流之间互不影响", lambda: interleaved(pkg.PcgStreams(9)) == {0: seq(pkg.PcgStreams(9), 0, 3), 1: seq(pkg.PcgStreams(9), 1, 2)}),
    ("拆流公式可复算", lambda: all(pkg.PcgStreams(5).split(s) == (s * 1103515245 + 12345) % (2 ** 31) for s in (0, 1, 2, 12345, 2 ** 31 - 1))),
    ("分叉等于拆流链", lambda: pkg.PcgStreams(5).fork(10) == chain(pkg.PcgStreams(5), 10) and len(chain(pkg.PcgStreams(5), 10)) == 10 and pkg.PcgStreams(5).fork(0) == []),
    ("派生与拆流无副作用", lambda: fork_keeps_state(pkg.PcgStreams(7), pkg.PcgStreams(7), 3, 6) and split_keeps_state(pkg.PcgStreams(7), pkg.PcgStreams(7), 3) and fork_keeps_state(pkg.PcgStreams(5), pkg.PcgStreams(5), 0, 0)),
    ("重置可重放且隔离", lambda: reset_replays(pkg.PcgStreams(13), 0) and reset_replays(pkg.PcgStreams(13), 4) and reset_isolated(pkg.PcgStreams(9), pkg.PcgStreams(9), 0, 1, 2)),
    ("零种子与大流编号", lambda: len(seq(pkg.PcgStreams(0), 0, 4)) == 4 and len(set(seq(pkg.PcgStreams(0), 0, 4))) == 4 and len(set(seq(pkg.PcgStreams(1), 10 ** 6, 4))) == 4),
    ("推进次数恰为 n", lambda: adv_exact()),
    ("跳跃等于连续取值", lambda: jump_matches(0) and jump_matches(1) and jump_matches(37) and jump_matches(1000) and jump_matches(20000)),
    ("跳跃可叠加且流隔离", lambda: jump_adds() and jump_isolated()),
    ("跳跃计数与重置", lambda: jump_adv()),
    ("组合次数对数界", lambda: jump_ops_bound()),
    ("跳跃性能门槛", lambda: jump_perf()),
    ("非法参数与未开始", lambda: raises(ValueError, "种子", lambda: pkg.PcgStreams(-1)) and raises(TypeError, "种子类型", lambda: pkg.PcgStreams(True)) and raises(TypeError, "种子类型", lambda: pkg.PcgStreams(3.5)) and raises(ValueError, "流编号", lambda: pkg.PcgStreams(1).next_u32(-1)) and raises(TypeError, "流编号类型", lambda: pkg.PcgStreams(1).jump("0", 2)) and raises(ValueError, "跳跃步数", lambda: pkg.PcgStreams(1).jump(0, -1)) and raises(TypeError, "跳跃步数类型", lambda: pkg.PcgStreams(1).jump(0, True)) and raises(ValueError, "派生个数", lambda: pkg.PcgStreams(1).fork(-2)) and raises(LookupError, "未开始", lambda: pkg.PcgStreams(1).reset(7))),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True

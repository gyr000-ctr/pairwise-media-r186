import math
import time

import pytest

import q25_pcgstream as pkg


def bad(fn):
    try:
        fn()
    except ValueError:
        return True
    return False


def seq(seed, stream, n):
    r = pkg.PcgStreams(seed)
    return [r.next_u32(stream) for _ in range(n)]


CASES = [
    ("同种子同序列", lambda: seq(42, 0, 5) == seq(42, 0, 5)),
    ("不同流不同序列", lambda: seq(42, 0, 5) != seq(42, 1, 5)),
    ("不同种子不同序列", lambda: seq(1, 0, 5) != seq(2, 0, 5)),
    ("流互不影响", lambda: ((lambda r: (r.next_u32(1), [r.next_u32(0) for _ in range(3)]))(pkg.PcgStreams(9)))[1] == seq(9, 0, 3)),
    ("流隔离", lambda: ((lambda r: (r.next_u32(0), r.next_u32(0), r.next_u32(1), r.next_u32(0)))(pkg.PcgStreams(9)))[3] == seq(9, 0, 3)[2]),
    ("取值在 32 位内", lambda: all(0 <= v < 2 ** 32 for v in seq(3, 0, 200))),
    ("一千个不重复", lambda: len(set(seq(11, 2, 1000))) == 1000),
    ("派生确定", lambda: pkg.PcgStreams(5).split(3) == pkg.PcgStreams(5).split(3)),
    ("批量派生互异", lambda: len(set(pkg.PcgStreams(5).fork(8))) == 8),
    ("派生 0 个", lambda: pkg.PcgStreams(5).fork(0) == []),
    ("重置可重放", lambda: ((lambda r: (r.next_u32(0), r.reset(0), r.next_u32(0)))(pkg.PcgStreams(13)))[0:3:2] == (seq(13, 0, 1)[0], seq(13, 0, 1)[0])),
    ("种子为零", lambda: len(seq(0, 0, 4)) == 4),
    ("大流编号", lambda: len(seq(1, 10 ** 6, 4)) == 4),
    ("非法种子", lambda: bad(lambda: pkg.PcgStreams(-1)) and bad(lambda: pkg.PcgStreams(True))),
    ("非法流编号", lambda: bad(lambda: pkg.PcgStreams(1).next_u32(-1)) and bad(lambda: pkg.PcgStreams(1).fork(-2))),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True

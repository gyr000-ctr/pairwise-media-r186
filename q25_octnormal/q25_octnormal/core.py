"""八面体法线编码与象限格元索引（仅标准库）。"""

import math

_MIN_BITS = 2
_MAX_BITS = 16
_MIN_CELLS = 1
_MAX_CELLS = 16


def _check_bits(bits):
    if not isinstance(bits, int) or not (_MIN_BITS <= bits <= _MAX_BITS):
        raise ValueError(
            "位宽：需为 %d..%d 之间的整数，收到 %r" % (_MIN_BITS, _MAX_BITS, bits)
        )


def _check_real(x, prefix="分量"):
    if not isinstance(x, (int, float)) or isinstance(x, bool):
        raise TypeError("%s：需为实数，收到 %r" % (prefix, x))
    return float(x)


def _normalize_l1(n):
    """校验三维法线并做 L1 归一化（径向投影保持方向）。"""
    try:
        x0, y0, z0 = n[0], n[1], n[2]
    except (TypeError, IndexError, KeyError):
        raise ValueError("维度：法线必须是含三个分量的序列") from None
    x = _check_real(x0)
    y = _check_real(y0)
    z = _check_real(z0)
    if not (math.isfinite(x) and math.isfinite(y) and math.isfinite(z)):
        raise ValueError("非有限：法线分量必须均为有限值")
    denom = abs(x) + abs(y) + abs(z)
    if denom == 0.0:
        raise ValueError("零向量：无法归一化零向量")
    inv = 1.0 / denom
    return x * inv, y * inv, z * inv


def _sign_nonneg(x):
    return 1.0 if x >= 0.0 else -1.0


def encode(n):
    """法线转平面坐标 (u, v)。

    先做 L1 径向投影；z>=0 时 |u|+|v|<=1，z<0 时折叠到外圈。
    非单位向量按方向归一化处理。
    """
    x, y, z = _normalize_l1(n)
    if z >= 0.0:
        return x, y
    u = (1.0 - abs(y)) * _sign_nonneg(x)
    v = (1.0 - abs(x)) * _sign_nonneg(y)
    return u, v


def decode(u, v):
    """平面坐标转法线，严格逆运算并重新 L2 归一化。"""
    au, av = abs(u), abs(v)
    if au + av <= 1.0:
        x, y, z = u, v, 1.0 - au - av
    else:
        x = (1.0 - av) * _sign_nonneg(u)
        y = (1.0 - au) * _sign_nonneg(v)
        z = 1.0 - au - av  # 此分支下为负，仅给出正确半球，模长由重归一化修正
    inv = 1.0 / math.sqrt(x * x + y * y + z * z)
    return x * inv, y * inv, z * inv


def quantize(u, v, bits):
    """量化到 [0, 2^b-1] 整数网格（就近取整，端点钳制）。"""
    _check_bits(bits)
    u = _check_real(u)
    v = _check_real(v)
    hi = (1 << bits) - 1
    half = hi * 0.5
    qu = int(math.floor((u + 1.0) * half + 0.5))
    qv = int(math.floor((v + 1.0) * half + 0.5))
    if qu < 0:
        qu = 0
    elif qu > hi:
        qu = hi
    if qv < 0:
        qv = 0
    elif qv > hi:
        qv = hi
    return qu, qv


def dequantize(qu, qv, bits):
    """整数网格反量化到 [-1, 1]。"""
    if not (isinstance(qu, int) and isinstance(qv, int)) or isinstance(qu, bool) or isinstance(qv, bool):
        raise TypeError("索引类型：量化索引必须为整数")
    _check_bits(bits)
    hi = (1 << bits) - 1
    if not (0 <= qu <= hi and 0 <= qv <= hi):
        raise IndexError("索引范围：量化索引须落在 [0, %d]" % hi)
    scale = 2.0 / hi
    return -1.0 + qu * scale, -1.0 + qv * scale


def snap(n, bits):
    """编码 -> 量化 -> 反量化 -> 解码的完整往返。"""
    _check_bits(bits)
    u, v = encode(n)
    qu, qv = quantize(u, v, bits)
    ru, rv = dequantize(qu, qv, bits)
    return decode(ru, rv)


class NormalIndex:
    """按象限与每象限 cells*cells 粗格组织的法线索引。"""

    def __init__(self, bits, cells=4):
        _check_bits(bits)
        if not isinstance(cells, int) or isinstance(cells, bool) or not (
            _MIN_CELLS <= cells <= _MAX_CELLS
        ):
            raise ValueError(
                "格数：需为 %d..%d 之间的整数，收到 %r"
                % (_MIN_CELLS, _MAX_CELLS, cells)
            )
        self.bits = bits
        self.cells = cells
        self._buckets = {}
        self._count = 0
        self._visited = 0

    def _key(self, n):
        u, v = encode(n)
        c = self.cells
        cu = int((u + 1.0) * 0.5 * c)
        cv = int((v + 1.0) * 0.5 * c)
        if cu < 0:
            cu = 0
        elif cu >= c:
            cu = c - 1
        if cv < 0:
            cv = 0
        elif cv >= c:
            cv = c - 1
        quadrant = (2 if u < 0.0 else 0) + (1 if v < 0.0 else 0)
        return quadrant, cu, cv

    def add(self, n):
        """按格元插入法线，只进入本格。"""
        key = self._key(n)
        bucket = self._buckets.get(key)
        if bucket is None:
            bucket = []
            self._buckets[key] = bucket
        bucket.append(self._count)
        self._count += 1

    def lookup(self, n):
        """只返回同格候选下标，并把候选数累加进 visited。"""
        key = self._key(n)
        bucket = self._buckets.get(key)
        if bucket is None:
            return []
        self._visited += len(bucket)
        return list(bucket)

    def visited(self):
        """自上次重置起访问的候选数。"""
        return self._visited

    def reset_stats(self):
        """清零访问计数。"""
        self._visited = 0

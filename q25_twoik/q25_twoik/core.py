"""两骨反向动力学（余弦定理 + 距离吸附 + 可达钳制 + 极向量，仅标准库）。"""

import math
from collections import OrderedDict

_NODES = 4097          # [|l1-l2|, l1+l2] 上的等距节点数
_INTERVALS = _NODES - 1  # 4096 个区间
_CACHE_LIMIT = 8       # 角度表缓存上限（骨长对）

_cache = OrderedDict()  # (l1, l2) -> (lo, hi, step, base, height)
_builds = 0             # 角度表建表次数


def evaluations():
    """返回角度表建表次数。"""
    return _builds


def reset_stats():
    """清空角度表缓存并把建表计数归零。"""
    global _builds
    _cache.clear()
    _builds = 0


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _check_bone(value, label):
    if not _is_number(value):
        raise TypeError("骨长类型: %s 必须为实数" % label)
    bone = float(value)
    if not math.isfinite(bone) or bone <= 0.0:
        raise ValueError("骨长: %s 必须为正的有限数" % label)
    return bone


def _check_point(point, dim_prefix, comp_prefix):
    """校验点：分量类型 -> 有限性 -> 维度，返回 float 元组。"""
    try:
        size = len(point)
    except TypeError:
        raise TypeError("%s: 点必须为序列" % comp_prefix)

    values = []
    for i in range(size):
        try:
            comp = point[i]
        except (IndexError, TypeError):
            raise TypeError("%s: 第 %d 个分量无法读取" % (comp_prefix, i))
        if not _is_number(comp):
            raise TypeError("%s: 第 %d 个分量必须为实数" % (comp_prefix, i))
        number = float(comp)
        if not math.isfinite(number):
            raise ValueError("非有限: 第 %d 个分量不是有限数" % i)
        values.append(number)

    if size != 2 and size != 3:
        raise ValueError("%s: 点必须为二维或三维" % dim_prefix)
    return tuple(values)


def _check_pole(pole, size):
    try:
        length = len(pole)
    except TypeError:
        raise TypeError("极向量分量: 极向量必须为序列")

    if length != size:
        raise ValueError("极向量维度: 需要 %d 维，得到 %d 维" % (size, length))

    values = []
    for i in range(length):
        comp = pole[i]
        if not _is_number(comp):
            raise TypeError("极向量分量: 第 %d 个分量必须为实数" % i)
        number = float(comp)
        if not math.isfinite(number):
            raise ValueError("非有限: 极向量第 %d 个分量不是有限数" % i)
        values.append(number)
    return values


def _build_table(l1, l2):
    """在 [|l1-l2|, l1+l2] 上建立 4097 个节点的角度表。

    对每个节点距离 d，用余弦定理求关节在「根->目标」轴上的基长 x 与
    垂直高度 h：x = (l1^2 + d^2 - l2^2) / (2d)，h = sqrt(l1^2 - x^2)。
    """
    lo = abs(l1 - l2)
    hi = l1 + l2
    step = (hi - lo) / _INTERVALS
    l1sq = l1 * l1
    l2sq = l2 * l2

    base = [0.0] * _NODES
    height = [0.0] * _NODES
    for k in range(_NODES):
        d = lo + k * step
        if d <= 0.0:
            # 仅当 l1 == l2 且 d == 0：关节可在任意方向，取基长 0、高度 l1。
            x = 0.0
            h = l1
        else:
            x = (l1sq + d * d - l2sq) / (2.0 * d)
            if x > l1:
                x = l1
            elif x < -l1:
                x = -l1
            inner = l1sq - x * x
            h = math.sqrt(inner) if inner > 0.0 else 0.0
        base[k] = x
        height[k] = h
    return lo, hi, step, base, height


def _get_table(l1, l2):
    global _builds
    key = (l1, l2)
    table = _cache.get(key)
    if table is not None:
        _cache.move_to_end(key)
        return table

    table = _build_table(l1, l2)
    _builds += 1
    _cache[key] = table
    if len(_cache) > _CACHE_LIMIT:
        _cache.popitem(last=False)  # FIFO 淘汰最旧的骨长对
    return table


def _default_perp(u):
    """在垂直于 u 的平面内取一个确定性的单位向量。"""
    size = len(u)
    idx = min(range(size), key=lambda i: abs(u[i]))
    proj = u[idx]
    q = [-proj * u[i] for i in range(size)]
    q[idx] += 1.0
    norm = math.sqrt(sum(c * c for c in q))
    return [c / norm for c in q]


def _perpendicular(u, pole):
    """优先把极向量投影到垂直平面并单位化；退化时退回默认垂直方向。"""
    if pole is not None:
        dot = 0.0
        for i in range(len(u)):
            dot += pole[i] * u[i]
        q = [pole[i] - dot * u[i] for i in range(len(u))]
        norm = math.sqrt(sum(c * c for c in q))
        if norm > 0.0:
            return [c / norm for c in q]
    return _default_perp(u)


def solve(root, target, l1, l2, pole=None):
    """求解两骨 IK。

    返回 (joint, end)。关节角由余弦定理决定，两根骨长度严格守恒；
    目标距离先钳制到可达区间 [|l1-l2|, l1+l2]，再吸附到最近的
    （4097 节点）角度表节点，末端到根的距离等于吸附后的距离。
    """
    l1f = _check_bone(l1, "l1")
    l2f = _check_bone(l2, "l2")

    origin = _check_point(root, "根维度", "根分量")
    goal = _check_point(target, "维度", "目标分量")
    if len(origin) != len(goal):
        raise ValueError("维度: 根与目标维度不一致")
    size = len(origin)

    pole_vec = _check_pole(pole, size) if pole is not None else None

    # 根 -> 目标 的方向与原始距离。
    delta = [goal[i] - origin[i] for i in range(size)]
    raw_distance = math.sqrt(sum(c * c for c in delta))
    if raw_distance > 0.0:
        u = [c / raw_distance for c in delta]
    else:
        u = [1.0] + [0.0] * (size - 1)

    lo, hi, step, base, height = _get_table(l1f, l2f)

    # 先钳制到可达区间。
    if raw_distance < lo:
        clamped = lo
    elif raw_distance > hi:
        clamped = hi
    else:
        clamped = raw_distance

    # 再吸附到最近的等距节点。
    k = int(round((clamped - lo) / step))
    if k < 0:
        k = 0
    elif k > _INTERVALS:
        k = _INTERVALS
    if k == 0:
        snapped = lo          # 端点精确落在可达区间边界
    elif k == _INTERVALS:
        snapped = hi
    else:
        snapped = lo + k * step

    x = base[k]
    h = height[k]

    p = _perpendicular(u, pole_vec)

    joint = tuple(origin[i] + u[i] * x + p[i] * h for i in range(size))
    end = tuple(origin[i] + u[i] * snapped for i in range(size))
    return joint, end

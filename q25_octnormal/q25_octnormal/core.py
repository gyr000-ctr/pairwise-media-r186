"""八面体法线编码（初始未实现，仅标准库）。"""


def encode(n):
    """法线转平面坐标"""
    raise NotImplementedError


def decode(u, v):
    """平面坐标转法线"""
    raise NotImplementedError


def quantize(u, v, bits):
    """量化到整数网格"""
    raise NotImplementedError


def dequantize(qu, qv, bits):
    """反量化"""
    raise NotImplementedError


def snap(n, bits):
    """编码量化解码"""
    raise NotImplementedError


class NormalIndex:
    """八面体法线编码"""

    def __init__(self, bits, cells=4):
        """构造：位宽与每象限格数"""
        raise NotImplementedError

    def add(self, n):
        """按格元插入法线"""
        raise NotImplementedError

    def lookup(self, n):
        """只返回同格候选下标"""
        raise NotImplementedError

    def visited(self):
        """自上次重置起访问的候选数"""
        raise NotImplementedError

    def reset_stats(self):
        """清零访问计数"""
        raise NotImplementedError

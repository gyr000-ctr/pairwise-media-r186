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

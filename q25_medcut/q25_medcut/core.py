"""中位切分调色板量化（初始未实现，仅标准库）。"""


def palette(pixels, k):
    """生成 k 色调色板"""
    raise NotImplementedError


def quantize(pixels, pal):
    """映射到最近色"""
    raise NotImplementedError


def max_error(pixels, pal):
    """最大通道误差"""
    raise NotImplementedError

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


class MedianCut:
    """中位切分调色板量化"""

    def __init__(self, pixels):
        """构造：校验像素"""
        raise NotImplementedError

    def build(self, k):
        """切分到 k 盒并返回调色板"""
        raise NotImplementedError

    def resorts(self):
        """盒子重排次数"""
        raise NotImplementedError

    def split_count(self):
        """切分次数"""
        raise NotImplementedError

    def reset_stats(self):
        """清零切分与重排计数"""
        raise NotImplementedError

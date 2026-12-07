"""PCM 交错与位深换算（初始未实现，仅标准库）。"""


def interleave(channels):
    """平面转交错"""
    raise NotImplementedError


def deinterleave(data, count):
    """交错转平面"""
    raise NotImplementedError


def pack(samples, bits, endian="le"):
    """样本打包成字节"""
    raise NotImplementedError


def unpack(data, bits, endian="le"):
    """字节解包成样本"""
    raise NotImplementedError


def rescale(samples, src_bits, dst_bits):
    """位深换算"""
    raise NotImplementedError


class PcmRing:
    """PCM 交错与位深换算"""

    def __init__(self, channels, capacity):
        """构造：声道数与块对齐容量"""
        raise NotImplementedError

    def write(self, channel, samples):
        """向指定声道增量写入"""
        raise NotImplementedError

    def snapshot(self):
        """按旧到新取每声道内容"""
        raise NotImplementedError

    def dirty_blocks(self):
        """自上次重置起写过的块数"""
        raise NotImplementedError

    def reset_stats(self):
        """清零脏块统计"""
        raise NotImplementedError

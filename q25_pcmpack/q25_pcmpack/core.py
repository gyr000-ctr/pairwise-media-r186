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

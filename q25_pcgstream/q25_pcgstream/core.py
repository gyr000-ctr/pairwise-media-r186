"""确定性随机流（初始未实现，仅标准库）。"""


class PcgStreams:
    """确定性随机流"""

    def __init__(self, seed):
        """构造：种子"""
        raise NotImplementedError

    def next_u32(self, stream):
        """取下一个 32 位值"""
        raise NotImplementedError

    def jump(self, stream, n):
        """快速幂跳跃 n 步"""
        raise NotImplementedError

    def ops(self):
        """上一次跳跃的组合运算次数"""
        raise NotImplementedError

    def advances(self, stream):
        """该流已推进的状态数"""
        raise NotImplementedError

    def split(self, stream):
        """派生新流编号"""
        raise NotImplementedError

    def fork(self, n):
        """批量派生"""
        raise NotImplementedError

    def reset(self, stream):
        """回卷该流状态与计数"""
        raise NotImplementedError

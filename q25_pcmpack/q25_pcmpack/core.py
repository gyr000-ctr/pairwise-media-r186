"""PCM 交错/解交错、打包解包、位深换算与每声道环缓冲。

仅使用 Python 标准库。

错误消息均以“类别名:”开头，便于调用方按前缀区分：
    位深        ValueError   不支持的采样位深
    字节序      TypeError    endian 不是 "le"/"be"
    样本越界    OverflowError 样本超出指定位深的有符号范围
    样本类型    TypeError    样本不是 int（bool 也按类型错误拒绝）
    声道数      ValueError   声道数为 0 或非法
    声道长度    ValueError   各声道样本数不一致
    容量        ValueError   环容量不是 64 的正整数倍
    声道索引    IndexError   写入的声道下标越界
"""

BLOCK_SAMPLES = 64
SUPPORTED_BITS = (8, 16, 24, 32)


def _check_bits(bits):
    if type(bits) is not int or bits not in SUPPORTED_BITS:
        raise ValueError(f"位深: 仅支持 {SUPPORTED_BITS} 位，收到 {bits!r}")


def _check_endian(endian):
    if endian == "le":
        return "little"
    if endian == "be":
        return "big"
    raise TypeError(f"字节序: endian 只能是 'le' 或 'be'，收到 {endian!r}")


def interleave(channels):
    """平面（每声道一个序列）转交错：[L, R] -> [L0, R0, L1, R1, ...]。

    只读取输入，不修改任何声道序列。所有声道长度必须一致。
    """
    try:
        channel_count = len(channels)
    except TypeError:
        raise ValueError("声道数: channels 必须是声道序列（支持 len）") from None
    if channel_count == 0:
        raise ValueError("声道数: 至少需要一个声道，收到空序列")

    lengths = []
    for channel in channels:
        try:
            lengths.append(len(channel))
        except TypeError:
            raise ValueError("声道长度: 每个声道必须是具有长度的样本序列") from None

    frame_count = lengths[0]
    for length in lengths[1:]:
        if length != frame_count:
            raise ValueError(f"声道长度: 所有声道长度必须一致，实际长度为 {lengths}")

    return [sample for frame in zip(*channels) for sample in frame]


def deinterleave(data, count):
    """交错数据转平面：返回 count 个声道列表，每个声道按步长 count 取样。

    不修改输入 data。count 必须为正整数。
    """
    if type(count) is not int or count <= 0:
        raise ValueError(f"声道数: 声道数必须是正整数，收到 {count!r}")
    return [list(data[channel::count]) for channel in range(count)]


def pack(samples, bits, endian="le"):
    """把整数样本按指定有符号位深与字节序打包为 bytes（二进制补码）。"""
    _check_bits(bits)
    order = _check_endian(endian)

    width = bits // 8
    low = -(1 << (bits - 1))
    high = (1 << (bits - 1)) - 1

    packed = bytearray()
    for sample in samples:
        # 用精确类型检查：bool 是 int 的子类，但不是合法 PCM 样本类型。
        if type(sample) is not int:
            raise TypeError(
                f"样本类型: 样本必须是 int，收到 {type(sample).__name__}: {sample!r}"
            )
        if sample < low or sample > high:
            raise OverflowError(
                f"样本越界: 样本 {sample} 超出 {bits} 位有符号范围 [{low}, {high}]"
            )
        packed.extend(sample.to_bytes(width, order, signed=True))
    return bytes(packed)


def unpack(data, bits, endian="le"):
    """把 pack 产生的字节按有符号补码还原为整数样本列表。"""
    _check_bits(bits)
    order = _check_endian(endian)

    width = bits // 8
    return [
        int.from_bytes(data[offset:offset + width], order, signed=True)
        for offset in range(0, len(data), width)
    ]


def rescale(samples, src_bits, dst_bits):
    """位深换算：升位左移补低位，降位算术右移并钳到目标有符号范围。

    同一位深时原样返回（仍钳到该位深范围）。
    """
    _check_bits(src_bits)
    _check_bits(dst_bits)

    if dst_bits > src_bits:
        shift = dst_bits - src_bits
        converted = [sample << shift for sample in samples]
    elif dst_bits < src_bits:
        shift = src_bits - dst_bits
        converted = [sample >> shift for sample in samples]
    else:
        converted = list(samples)

    low = -(1 << (dst_bits - 1))
    high = (1 << (dst_bits - 1)) - 1
    return [
        low if value < low else high if value > high else value
        for value in converted
    ]


class PcmRing:
    """每声道一个定长环形缓冲，容量为 64 的倍数；写满后覆盖最旧样本。

    脏块以 64 个样本为一块，按 (声道, 块号) 去重记账；``dirty_blocks``
    返回自上次 ``reset_stats`` 以来被写过的不同块总数。
    """

    __slots__ = (
        "_channels",
        "_capacity",
        "_blocks_per_channel",
        "_buffers",
        "_positions",
        "_written",
        "_dirty",
    )

    def __init__(self, channels, capacity):
        if type(channels) is not int or channels <= 0:
            raise ValueError(
                f"声道数: 声道数必须是正整数，收到 {channels!r}"
            )
        if type(capacity) is not int or capacity <= 0 or capacity % BLOCK_SAMPLES != 0:
            raise ValueError(
                f"容量: 环容量必须是 {BLOCK_SAMPLES} 的正整数倍，收到 {capacity!r}"
            )

        self._channels = channels
        self._capacity = capacity
        self._blocks_per_channel = capacity // BLOCK_SAMPLES
        self._buffers = [[0] * capacity for _ in range(channels)]
        # 下一个写入位置（模 capacity）。
        self._positions = [0] * channels
        # 该声道累计写入样本数（不随回绕减少）。
        self._written = [0] * channels
        # 已写脏块的全局编码：channel * blocks_per_channel + block_index。
        self._dirty = set()

    @property
    def channels(self):
        return self._channels

    @property
    def capacity(self):
        return self._capacity

    def write(self, channel, samples):
        """向指定声道顺序追加一段样本；写满环后覆盖最旧数据。"""
        if type(channel) is not int or channel < 0 or channel >= self._channels:
            raise IndexError(
                f"声道索引: 声道下标 {channel!r} 越界，"
                f"有效范围为 [0, {self._channels - 1}]"
            )

        buffer = self._buffers[channel]
        capacity = self._capacity
        blocks_per_channel = self._blocks_per_channel
        dirty = self._dirty
        block_base = channel * blocks_per_channel
        position = self._positions[channel]
        written_count = 0

        for sample in samples:
            if type(sample) is not int:
                raise TypeError(
                    f"样本类型: 环缓冲样本必须是 int，"
                    f"收到 {type(sample).__name__}: {sample!r}"
                )
            buffer[position] = sample
            # 单样本只记账它实际落到的那个块。
            dirty.add(block_base + (position >> 6))
            position += 1
            if position == capacity:
                position = 0
            written_count += 1

        self._positions[channel] = position
        self._written[channel] += written_count

    def snapshot(self):
        """按从旧到新的顺序返回每个声道当前有效内容的副本。

        从未写入过的声道返回空列表；写入不足容量时返回全部已写样本，
        写满（或发生回绕）后返回容量长度的最新样本。
        """
        result = []
        for channel in range(self._channels):
            total_written = self._written[channel]
            if total_written == 0:
                result.append([])
                continue

            buffer = self._buffers[channel]
            capacity = self._capacity
            if total_written < capacity:
                result.append(buffer[:total_written])
            else:
                # position 指向下一个写入槽，也就是最旧有效样本所在位置。
                start = self._positions[channel]
                result.append(buffer[start:] + buffer[:start])
        return result

    def dirty_blocks(self):
        """返回自上次 reset_stats 以来写过的不同 (声道, 块) 数量。"""
        return len(self._dirty)

    def reset_stats(self):
        """清零脏块统计（不影响环内音频数据与写指针）。"""
        self._dirty.clear()

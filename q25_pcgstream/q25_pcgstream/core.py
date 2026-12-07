"""确定性随机流：PCG32（64 位 LCG 状态 + XSH RR 输出）与仿射快速幂跳跃。

仅使用 Python 标准库。

模型
----
* 每个流持有独立的 64 位线性同余状态 ``x``，单步推进为
  ``x' = (PCG_MUL * x + inc) mod 2**64``。PCG 的乘数取
  ``6364136223846793005``；增量 ``inc`` 由流编号按 PCG 惯例取奇数
  ``(stream << 1) | 1``，保证 LCG 满周期，且不同流参数不同、序列不同。
* 32 位输出是 PCG 的 XSH RR 变换：异或移位后按高位旋转量循环右移。
* 构造时按 PCG 标准播种流程，把 ``seed`` 作为 initstate、``stream``
  作为 initseq 派生每个流的初始状态；同种子同流因此同序，种子或流
  编号不同则状态/增量不同。
* ``next_u32`` 先输出当前状态的 32 位值再推进一次 LCG，并把该流的
  推进计数加一。
* ``jump(stream, n)`` 把 LCG 一步视为仿射变换 ``T(x)=a*x+c``，用二分
  快速幂求 ``T**n`` 后一次性作用于当前状态，耗时 O(log n) 与 n 大小
  无关；因为 ``T**n`` 与连续 n 次单步完全等价，跳跃后的输出序列与
  连续 n 次 ``next_u32`` 逐项相同，``advances`` 恰增 n。
* ``split`` 是题面指定的纯派生公式 ``(s*1103515245+12345) mod 2**31``，
  ``fork(n)`` 为从 0 起连续 split 的前 n 项，均不触碰任何流状态。
"""

MASK64 = (1 << 64) - 1
MASK32 = (1 << 32) - 1

# PCG 64 位 LCG 的标准乘数。
PCG_MUL = 6364136223846793005

# 题面指定的 split 派生常数（glibc rand 风格 LCG，模 2**31）。
SPLIT_MUL = 1103515245
SPLIT_ADD = 12345
SPLIT_MOD = 1 << 31


def _is_strict_int(value):
    """严格整数判定。

    ``bool`` 是 ``int`` 的子类，但规格要求布尔值按类型错误拒绝，
    因此这里显式排除。
    """
    return isinstance(value, int) and not isinstance(value, bool)


def stream_increment(stream):
    """由流编号派生 PCG 增量：恒为奇数（模 2**64）。"""
    return ((stream << 1) | 1) & MASK64


def pcg32_output(state):
    """PCG XSH RR 64->32 输出：异或移位 + 循环右移。"""
    xorshifted = (((state >> 18) ^ state) >> 27) & MASK32
    rot = state >> 59  # 0..31
    return (
        (xorshifted >> rot)
        | (xorshifted << (-rot & 31))
    ) & MASK32


def affine_power(mul, inc, n):
    """求仿射变换 ``T(x) = mul*x + inc (mod 2**64)`` 的 n 次复合。

    返回 ``(a, c, ops)``，满足 ``T**n(x) == (a*x + c) & MASK64``；
    ``ops`` 是二分快速幂过程中实际执行的仿射组合（复合）次数。

    所有中间结果都掩码到 64 位，与 LCG 的模 2**64 语义一致。
    """
    result_a, result_c = 1, 0          # 恒等变换 T**0
    base_a, base_c = mul & MASK64, inc & MASK64  # T**(2**k)
    ops = 0
    while n:
        if n & 1:
            # result <- base ∘ result:
            #   base(result(x)) = base_a*(result_a*x+result_c)+base_c
            ra, rc = result_a, result_c
            result_a = (base_a * ra) & MASK64
            result_c = (base_a * rc + base_c) & MASK64
            ops += 1
        # base <- base ∘ base（平方）
        new_c = (base_a * base_c + base_c) & MASK64
        base_a = (base_a * base_a) & MASK64
        base_c = new_c
        ops += 1
        n >>= 1
    return result_a, result_c, ops


class PcgStreams:
    """多流确定性 PCG32 随机流，支持按流计数、回卷与对数级跳跃。"""

    def __init__(self, seed):
        if not _is_strict_int(seed):
            raise TypeError(
                f"种子类型: seed 必须是 int，实际为 {type(seed).__name__}"
            )
        if seed < 0:
            raise ValueError(f"种子: seed 必须为非负整数，实际为 {seed}")
        self._seed = seed
        # stream -> 该流当前 64 位 LCG 状态（懒启动）。
        self._states = {}
        # stream -> 该流累计推进的 LCG 步数（等于 next_u32 次数 + 跳跃步数）。
        self._advances = {}
        # 最近一次 jump 的仿射组合次数；初始/零步跳跃为 0。
        self._last_ops = 0

    # ------------------------------------------------------------------
    # 参数校验
    # ------------------------------------------------------------------
    @staticmethod
    def _check_stream(stream):
        if not _is_strict_int(stream):
            raise TypeError(
                f"流编号类型: stream 必须是 int，实际为 {type(stream).__name__}"
            )
        if stream < 0:
            raise ValueError(
                f"流编号: stream 必须为非负整数，实际为 {stream}"
            )

    @staticmethod
    def _check_nonneg_count(value, value_prefix, type_prefix):
        if not _is_strict_int(value):
            raise TypeError(
                f"{type_prefix}: 必须是 int，实际为 {type(value).__name__}"
            )
        if value < 0:
            raise ValueError(f"{value_prefix}: 必须为非负整数，实际为 {value}")

    # ------------------------------------------------------------------
    # 每流状态
    # ------------------------------------------------------------------
    def _initial_state(self, stream):
        """按 PCG 标准播种流程由 (seed, stream) 派生流的初始 64 位状态。

        对应 PCG 的 ``pcg32_srandom``：state 从 0 出发先走一步 LCG
        （得到增量 inc），加上种子 initstate，再走一步 LCG。
        """
        inc = stream_increment(stream)
        state = inc                          # T(0) = inc
        state = (state + (self._seed & MASK64)) & MASK64
        state = (PCG_MUL * state + inc) & MASK64
        return state

    def _ensure_started(self, stream):
        """返回流当前状态；未启动则按种子/流编号懒初始化。"""
        state = self._states.get(stream)
        if state is None:
            state = self._initial_state(stream)
            self._states[stream] = state
            self._advances[stream] = 0
        return state

    # ------------------------------------------------------------------
    # 公共 API
    # ------------------------------------------------------------------
    def next_u32(self, stream):
        """推进指定流一步并返回其下一个 32 位无符号值。"""
        self._check_stream(stream)
        state = self._ensure_started(stream)
        value = pcg32_output(state)
        inc = stream_increment(stream)
        self._states[stream] = (PCG_MUL * state + inc) & MASK64
        self._advances[stream] = self._advances.get(stream, 0) + 1
        return value

    def jump(self, stream, n):
        """用仿射快速幂把指定流一次性向前推进 n 步。

        推进后该流的输出序列与连续调用 n 次 ``next_u32`` 逐项相同，
        ``advances(stream)`` 恰增加 n；本次组合次数可由 ``ops()`` 读取。
        """
        self._check_stream(stream)
        self._check_nonneg_count(
            n, "跳跃步数", "跳跃步数类型"
        )
        state = self._ensure_started(stream)
        inc = stream_increment(stream)
        jump_a, jump_c, ops = affine_power(PCG_MUL, inc, n)
        self._states[stream] = (jump_a * state + jump_c) & MASK64
        self._advances[stream] = self._advances.get(stream, 0) + n
        self._last_ops = ops

    def ops(self):
        """返回最近一次 ``jump`` 的仿射组合次数（与 n 的对数同阶）。"""
        return self._last_ops

    def advances(self, stream):
        """返回指定流已推进的状态数；从未使用的流返回 0。"""
        self._check_stream(stream)
        return self._advances.get(stream, 0)

    def split(self, stream):
        """按题面公式派生新流编号：``(s*1103515245+12345) mod 2**31``。

        纯函数：不依赖实例状态，也不产生任何副作用。
        """
        self._check_stream(stream)
        return (stream * SPLIT_MUL + SPLIT_ADD) % SPLIT_MOD

    def fork(self, n):
        """返回从 0 起连续 split 的前 n 项（长度恰为 n）。

        不修改任何流的状态或计数；``fork(0)`` 返回空列表。
        """
        self._check_nonneg_count(n, "派生个数", "派生个数类型")
        result = []
        current = 0
        for _ in range(n):
            current = self.split(current)
            result.append(current)
        return result

    def reset(self, stream):
        """把指定流回卷到由种子/流编号决定的初始状态并清零推进计数。

        只影响该流；对从未通过 ``next_u32``/``jump`` 启动的流抛出
        ``LookupError``。
        """
        self._check_stream(stream)
        if stream not in self._states:
            raise LookupError(
                f"未开始: 流 {stream} 尚未启动（未调用过 next_u32/jump），"
                f"不能 reset"
            )
        self._states[stream] = self._initial_state(stream)
        self._advances[stream] = 0

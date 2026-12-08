# q25_pcgstream

## 题面（可直接粘贴）

确定性随机流与跳跃推进（PCG32 + 快速幂）。约束：64 位线性同余状态异或移位旋转出 32 位，同种子同流同序、异流异种子异序；每流独立 64 位状态，next_u32 只推进该流并使 advances 加一，reset 只回卷该流；jump(stream, n) 用仿射快速幂一次推进 n 步且耗时与 n 无关，跳跃后序列与连续 n 次调用逐项相同，advances 恰增 n，ops() 为本次跳跃组合次数且 ≤64·(log2(n)+1)，2000 次大跨步跳跃须 <400 ms；split 取 (s·1103515245+12345) mod 2^31，fork(n) 为从 0 起连续 split 的前 n 项且无副作用；边界含零种子、大流编号、跳跃零步与一步、未开始流、派生 0；错误：种子/流编号/派生个数/跳跃步数 ValueError，类型 TypeError，未开始 LookupError，前缀类别名加冒号。 工作目录为仓库内的 q25_pcgstream/；约束核对以仓库内可复跑的测试交付，验收：cd q25_pcgstream && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd q25_pcgstream && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：游戏开发
- 任务类型：功能开发
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖

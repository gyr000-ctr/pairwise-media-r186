# q25_pcgstream

## 题面（可直接粘贴）

确定性随机流（PCG32 + 流分叉 + 推进计数）。约束：64 位线性同余推进状态再异或移位与旋转出 32 位，同种子同流序列相同、不同流或种子序列不同；每流独立保存 64 位状态，next_u32 只推进被查询的流并把该流 advances 加一，取 n 个后 advances 恰为 n，reset 只回卷该流状态与计数，split 与 fork 无副作用；split 取 (s·1103515245+12345) mod 2^31，fork(n) 等于从 0 起连续 split 的前 n 项；60000 次取值（60 流各 1000 次）须 <400 ms 且 advances 之和为 60000；边界含零种子、大流编号、派生 0 个、未开始流 advances 为 0；错误可区分：种子/流编号/派生个数 ValueError，种子或流编号类型 TypeError，未开始 LookupError，消息前缀为类别名加冒号。 工作目录为仓库内的 q25_pcgstream/。 验收：cd q25_pcgstream && python -m pytest tests -q。 实现只允许使用 Python 标准库。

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

# q25_pcgstream

## 题面（可直接粘贴）

确定性随机流（PCG32 + 流分叉 + 可重放）。约束：以 64 位线性同余推进状态再做异或移位与旋转得到 32 位输出，同种子同流编号序列必须完全相同，不同流编号序列必须不同；split 必须取 (s·1103515245+12345) mod 2^31，fork(n) 必须逐项等于从 0 起连续 split 的前 n 项，split 与 fork 必须无副作用，任何流的下一个输出都不得改变；next_u32 只推进被查询的流，reset 只回卷该流，未取过值的流 reset 必须报错；错误可区分：种子非法 ValueError、种子类型错 TypeError、流编号非法 ValueError、流编号类型错 TypeError、派生个数非法 ValueError、未开始 LookupError，前缀分别为「种子:」「种子类型:」「流编号:」「流编号类型:」「派生个数:」「未开始:」；边界覆盖零种子、大流编号与派生 0 个。 工作目录为仓库内的 q25_pcgstream/。 验收：cd q25_pcgstream && python -m pytest tests -q。 实现只允许使用 Python 标准库。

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

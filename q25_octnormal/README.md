# q25_octnormal

## 题面（可直接粘贴）

八面体法线编码（单位球映射 + 量化 + 往返）。约束：encode 必须把单位法线映射到 XY 平面，z≥0 时 |u|+|v|≤1、z<0 时折叠到外圈使 |u|+|v|≥1，decode 必须严格逆运算并重新归一化；quantize 与 dequantize 必须在整数网格上精确互逆，任意 0≤k≤2^b−1 都满足 quantize(dequantize(k,m,b),b)==(k,m)，两侧端点必须可表示；反量化回代误差必须 ≤1/(2^b−1) 且可复算，8 位往返夹角 ≤2 度且位宽越高不增；错误必须可区分：位宽非法抛 ValueError、维度错或零向量或非有限抛 ValueError、分量类型错抛 TypeError、索引类型错抛 TypeError、索引越界抛 IndexError，消息前缀分别为「位宽:」「维度:」「零向量:」「非有限:」「分量:」「索引类型:」「索引范围:」；边界覆盖轴向量与非单位向量。 工作目录为仓库内的 q25_octnormal/。 验收：cd q25_octnormal && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd q25_octnormal && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图形渲染
- 任务类型：功能开发
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖

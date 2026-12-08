# q25_octnormal

## 题面（可直接粘贴）

八面体法线编码与象限格元索引（单位球映射 + 量化互逆 + 粗格索引）。约束：encode 把单位法线映到 XY 平面（z≥0 时 |u|+|v|≤1，z<0 折到外圈），decode 严格逆运算并重新归一化；quantize/dequantize 在整数网格精确互逆，任意 0≤k≤2^b−1 满足往返，反量化误差 ≤1/(2^b−1)，8 位往返夹角 ≤2 度且位宽越高不增；NormalIndex 按象限与每象限 cells×cells 粗格建索引，add 只入本格、lookup 只访问同格候选并把候选数累加进 visited，visited 须远小于全表；10000 个法线建索引后逐点查询 <400 ms；边界含轴向量、非单位向量、空格、cells 取 1 与 16；错误可区分：位宽/格数/维度/零向量/非有限 ValueError，分量/索引类型 TypeError，索引范围 IndexError，消息前缀为类别名加冒号。 工作目录为仓库内的 q25_octnormal/；约束核对以仓库内可复跑的测试交付，验收：cd q25_octnormal && python -m pytest tests -q。 实现只允许使用 Python 标准库。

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

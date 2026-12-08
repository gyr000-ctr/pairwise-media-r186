# q25_pcmpack

## 题面（可直接粘贴）

PCM 打包与每声道环缓冲（交错/平面互逆 + 位深缩放 + 块级脏计数）。约束：交错与解交错互逆且不改入参，pack/unpack 对 8/16/24/32 位与两字节序逐字节补码正确、往返还原，rescale 升位左移、降位右移并钳到范围；PcmRing 每声道一个定长环（容量为 64 的倍数，写满覆盖最旧），单写只记账落到的块，增量写与全写逐样本一致，dirty_blocks 统计 reset_stats 后写过的块数；200000 次单样本写入 4 声道 4096 环须 <400 ms、dirty_blocks 为 256；边界含空输入、单声道、单帧、负样本、极值、写满回绕；错误可区分：位深 ValueError、字节序 TypeError、样本越界 OverflowError、样本类型 TypeError、声道数/容量 ValueError、声道索引 IndexError，消息前缀为类别名加冒号。 工作目录为仓库内的 q25_pcmpack/；约束核对以仓库内可复跑的测试交付，验收：cd q25_pcmpack && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd q25_pcmpack && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：音视频处理
- 任务类型：功能开发
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖

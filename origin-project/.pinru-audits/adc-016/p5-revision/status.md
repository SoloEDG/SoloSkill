# adc-016 独立 P5 重审

按同一冻结基线统计，0-1 通过 4/6，Feature 通过 3/6。原 0-1 第 2 题按原题和原快照沿用其独立 P5 判定；其余六条为新获独立通过的研究稿。

本轮只推进 P5。根题面、工程冻结清单及两个 TXT 库按原状态保留。新稿的真实入口整链路预算和 P6 仍需单独验收。冻结工程 make check 复跑 10 项通过。

| 题位 | 当前独立 P5 | 复核与限制 |
| --- | --- | --- |
| gen-01 | 通过 | 整份局部合计与按原版本重核，两条数值路线实测。 [证据](review-gen01-v2.md) |
| gen-02 | 通过 | 原题原冻结基线沿用 P5；原 P6 仍不通过。 [证据](../review-gen-a.md) |
| gen-03 | 通过 | 封闭证据解释的全部来源与可发布训练行。 [证据](review-gen03-v3.md) |
| gen-04 | 通过 | 与冻结 Replay 版本绑定的可安全提前交付前缀。 [证据](review-gen03-gen04-v2.md) |
| gen-05 | 未通过 | 固定身份快照上的精确费用流仍能按预算完整交付。 [证据](review-feature03-gen05.md) |
| gen-06 | 未通过 | 完整二维计数及校验能通过预算，当前稿跨阶段证据不足。 [证据](review-gen06-v2.md) |
| feature-01 | 通过 | 固定步梯度历史口径后，日志重放与证明完整的摘要均通过。 [证据](review-feature01-v2.md) |
| feature-02 | 预筛未送审 | 作者预筛发现普通 SVD 子空间投影中位约 0.49 ms，未提交独立复核。 [证据](commitment-bench.json) |
| feature-03 | 通过 | 增量实体字典的两个状态方案通过所有 2,523 单切点及逐字节。 [证据](review-feature03-gen05.md) |
| feature-04 | 通过 | 32 MiB 正文下两个有界方案，精确验证等价和冲突重送。 [证据](review-feature04.md) |
| feature-05 | 未通过 | 当前稿热点同窗使简单二维选单可行。后续变长压力也有常规精确捷径，见 f05-mixed-short-independent.md。 [证据](review-feature05-v2.md) |
| feature-06 | 未通过 | 事先固定前缀的精确检验能达到当前早放行和风险上界。 [证据](review-feature06-gen06.md) |

每题对应的题面路径、SHA-256 和复核报告见 [status.json](status.json)。两库 SHA-256 和条数见 [回读日志](banks-recheck.log)。

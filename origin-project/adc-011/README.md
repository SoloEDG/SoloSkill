# ADC-011 变长序列梯度累积计权对齐实验台

Python 3 标准库数值实验台。五个职责模块为 `sequences`（变长与填充输入）、`batching`（设备和微批切分）、`loss`（局部损失及有效 Token 统计）、`accumulation`（梯度累计）、`validation`（完整批次基准对照）。`python3 -m adc011` 展示每个微批的损失和分母；`python3 -m unittest discover -s tests -v` 验证切分、空批和末尾不足周期；`python3 bench.py` 运行可重复负载基准。

当前模型是一参数标量线性预测器，损失为有效 Token 的平方误差均值。填充位置不计数。样本、初始参数与设备分配均固定，便于对照。该基线不宣称真实跨进程训练或分布式通信。

[项目提示词](adc-011_提示词_1209.md)按技能模板列出 10 条 0-1、10 条 Feature、2 条 Bug；资格与预算证据记录在项目外验收目录。

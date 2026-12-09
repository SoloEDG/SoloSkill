# ADC-012 多路复用流式帧解析与通道隔离工作台

Python 3 标准库实现。五个职责模块是 `protocol`（帧格式）、`interleave`（交错输入夹具）、`channels`（通道组装状态）、`recovery`（取消与重新开启语义）、`validation`（任意切分对照）。运行 `python3 -m adc012` 查看交错消息；`python3 -m unittest discover -s tests -v` 检查逐字节切分、截断和通道隔离；`python3 bench.py` 测量固定交错流。

帧头为标志、通道编号、两字节大端载荷长度，数据帧可标记消息结束。取消只清空对应通道的部分消息；显式重新开启后可继续接收。每通道未完成消息限制为 1 MiB。

[项目提示词](adc-012_提示词_1209.md)按技能模板列出 10 条 0-1、10 条 Feature、2 条 Bug；资格与预算证据记录在项目外验收目录。

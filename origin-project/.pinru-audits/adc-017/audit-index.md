# adc-017 验收索引

工程为变长符号序列对齐训练台。根目录题面版式包含 0-1 代码生成 6 条、Feature 迭代 6 条。以验收 JSON 的独立结论为准。所有解题和参照原型均在基线目录以外。原始轨迹只包含相应题面和独立解题环境。

## 冻结基线和两级查重

- [工程说明](../../adc-017/README.md)、[根题面](../../adc-017/adc-017_提示词_1210.md)、[最终题面 SHA-256](prompt-manifest.json)。
- [容量与相邻题材排重](capacity.md)、[工程实施](implementation.md)、[冻结文件 SHA-256](manifest.json)、[冻结源码归档](baseline.tar.gz)。
- [基线验收](baseline.log)、[交付前编译、测试与基准复跑](baseline-final-verification.log)、[独立穷举和 ABI 探测](baseline-native-random-and-abi.log)、[版式预检](prompt-format.log)。
- [平台即时快照](platform-live.json)、[题目 TXT 与平台检索](history-scan.json)、[题材 TXT 写后回读](topic-bank.log)。查重含平台 816 条列表、83 条全文和本机题目 TXT 1,202 条，另复盘通过与废弃样本 26 条。
- [分布式与内核语义排重](own-dedup.md)、[流式解析语义排重、预算和探针](parser-evidence.md)、[曲率与稳定性排重、预算和探针](hvp-evidence.md)、[统计语义排重、预算和探针](statistical-evidence.md)。这些是出题时记录。[最终 66 个题对的复查](final-dedup.md)绑定根文件哈希。

## 逐题归因、独立判断和调用回指

- [验收结论 JSON](acceptance.json) 与 [原始 ID 索引](trace-index.json) 按实际正文 SHA-256 绑定。九条有正文变化的题面使用最终试跑目录 `p6-final`；其余三条使用 `p6`。同目录的 `meta.json`、`prompt.txt` 和 `trace.jsonl` 分别保留运行参数、题面和原始返回。较早正文和轨迹保留在项目外，当前结论以最终哈希匹配为准。
- P5 独立复核覆盖 [分布式](review-numeric.md)、[词表所有权最终复核](review-numeric-f01-final.md)、[紧凑流、截断原生内存和计数映射](review-final-numeric-parser.md)、[窗口监督、曲率和版本流](review-final-other.md)、[路径统计](review-final-statistics.md)。
- P6 独立复核覆盖 [分布式和解析复算](review-numeric-p6.md)、[窗口监督、曲率和版本流](review-final-other-p6.md)、[路径统计](review-final-statistics-p6.md)。验收 JSON 为每题链接其具体 P5 和 P6 记录。
- feature-01 两种所有者路径的追加探测保留了[原型极值反例](review-numeric-f01-owner-addendum.md)和[补偿版真进程复测](vocab-deferred-probe.log)。两份记录针对不同原型。

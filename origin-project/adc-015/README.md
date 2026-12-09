# ADC-015 分布式延迟直方图无提示排障台

Python 3 标准库。五个职责模块为 `snapshots`（节点窗口输入）、`buckets`（累计计数不变量）、`aggregate`（节点聚合）、`diagnose`（筛选和对照实验）、`evidence`（可复现证据报告）。运行 `python3 -m adc015` 只看请求总量、延迟总量、桶边界及累计计数；用 `--node` 与 `--window` 缩小范围，`--evidence` 查看约束差异。将含 `evidence`、`reason` 和 `replacements` 的 JSON 文件传给 `--candidate` 可对修正后的统计重新运行现有不变量检查；`python3 -m unittest discover -s tests -v` 检查正常及保留样本。

默认数据包含一个未在初始输出标注的统计异常。程序仅提供观测、筛选和重新聚合，不在默认报告里给出故障位置或原因。计数与延迟单位分别为请求和毫秒；桶边界为包含式上界，输入契约中的请求延迟位于 0～1000 毫秒。

[项目提示词](adc-015_提示词_1209.md)按技能模板列出 10 条 0-1、10 条 Feature、2 条 Bug；资格与预算证据记录在项目外验收目录。

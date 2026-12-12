# adc-025 交付索引

工程：/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-025
题面：adc-025_提示词_1212.md，9道Feature迭代、2道功能优化、1道Bug修复，共12题；参照adc-020单段完整业务目标、资源及边界契约版式。
源码冻结xml-v1，SHA256 c7ed311041b8c6a0bccaecb015ce7d37c5ed77394f65b31ddb1a4d7be525763b。15文件，7个真实模块，未合并隔离答案。题面独立哈希，见acceptance.json。

工程make check的14项测试通过；UTF8/UTF16全部单切点共257种、两种编码各100个随机切分计划通过。log/cut实际路径为logs/cut-matrix.json；主日志logs/check.log和logs/final-check.log。SAX简单方案挑战logs/sax-challenge.json；基准logs/benchmark.json。

不是完整XPath；支持绝对child/descendant路径、名称测试及属性常量等值。命名空间与静态查询上下文、独立子树和文档顺序有真实链路。源中保留未来谓词、共享结果等能力缺口，也有独立审查发现的CR字符往返、NCName拒绝及失败前缀结果差异等已知行为缺陷；不把普通测试通过称为完整规范符合性认证。

数量：研究方向12，格式完整题面12，成文候选0，合格0。两先导来自同一冻结基线：R01未来子内容谓词、R02共享子树保留。完整独立运行在traces/，实现不进入基线，在solutions/。返回调用总上界13/10，未排除轮询也不足P6的50；盲审R01三维不足，R02仅H2达困难、H1/H3不足。各题其余预算、全状态语义排重、P5/P6及读者未齐项保持待验。格式标签不等于困难结论。

已按用户“无论结果最终都生成提示词文档”要求交付12题，不因门槛失败撤回文档，也不篡改验收状态。未改变题材、编号、题量，未平台提交。若继续要求全部合格，需重选可超越普通SAX和共享所有权的真实目标；容量建议见capacity.md，改变锁定条件前仍须用户选择。

两级TXT：项目题材按真实状态记录在project_topics.txt，topicId adc-025-xml-stream-selection；每次事件前后哈希、项目/事件数见registry-events.jsonl。题目库1202条全文哈希不变，新增0；完整题面暂为formatted_pending_qualification，不冒充候选归档。

完整结构化验收acceptance.json，研究capacity.md，架构architecture.md，命令与实测logs/，独立审查reviews/，隔离挂载logs/*-isolation.json，所有原始工具调用与返回traces/。

最终独立复核见reviews/FINAL_REVIEW.md：R01有效调用13（混合全排保守9），R02有效10（保守9）；独立25/24测试与任务资源断言通过，但两者非法QName正确性缺陷仍在，不能称全目标通过。题材库最新revision4、20身份45事件，读取时全文哈希abe7aecd4b2d06f5fe5f9aed7816581a4ca443f0d15c37d19e74c473efc397b2；实际最新状态以integrity-final.json为准。题面SHA256 ddc87463396a076d0023b0bfb8168cdf9448853ce2afb74ece44444d4b0bd535。

# adc-024 交付记录

2026-12-12。工程与12题完整格式文档已生成；不属于合格题集。研究12、格式题面12、成文候选0、合格0、平台提交0。8 Feature迭代、2功能优化、2 Bug修复。全部12题完成同一轮独立读者回读，四处必要歧义修订后复核；H3为11fail、1pending，P5整体对应11fail/1pending。没有以题面【困难】标签替代资格。

工程位置`/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-024`，根题面`adc-024_提示词_1212.md`（18160字节）。架构与复杂度参照用户给的adc-020，未复用其代码、验收或题目核心。源码自写FlatBuffers/IPC/schema/字典/布局/数组/credit，7个业务职责模块；PyArrow只在tools与项目外参照使用，IPC包不导入其reader。LZ4仅压缩原语。运行范围、拒绝类型与codec在README公开，不声称全Arrow兼容。

验证：make check（指定已安装环境Python）在macOS与Linux均6项测试通过，单项内包括真实4种IPC夹具的逐字节、全部单切口、随机块、逐位置截断、字典替换旧批次和credit；make bench完成五轮及独立峰值。PyArrow21真实writer/期望值与引擎一致；同语义PyArrow reader性能参照另存。性能值及计量限制详见measurement.md、logs/。

两代表题在相同baseline.tar的干净容器副本独立实现，容器无网络/无宿主挂载，只读对应正常资料；独立审查者不看solver/作者分析。先导1预算定义失败，修订后的最终题没有重跑；先导2功能可用但严格资源/时序证据不足，存在物化/扁平分段等常规短解。所有失败、原始计时和自记轨迹保留pilot1-result/、pilot2-result/。没有故意增加工具调用凑50，没有把项目创建调用计入解题。进程可读范围的限制见acceptance.json isolation；整个agent工具harness依指令限制，不伪称宿主被OS完全隔离。

已复现真实缺口：null_count声明0但位图含null仍发布；压缩声明输出1B、实际2MiB、配置32KiB时，拒绝前Python峰19906946B，表明先完整解压后拒绝。ZSTD、Utf8View、连续独立流、无Schema后缀恢复分别由实际入口拒绝。真实缺口不等于困难题通过；其余任务负载和同语义预算未齐，全部最终全目标验收pending。

源码冻结SHA256 `edc76e627d226cd89cda9d0e07e70ad0248c516919b190ad465f367462175624`，逐文件清单baseline-manifest.json，隔离包baseline.tar。最终题面SHA256 `233418dd1263d27e7088d6061590b004981b21895de7c6d98d2433b93409edf2`，独立回读报告readback.md/readback-final.md。题面更新后源码逐文件未变。公共连续片段检查66对，最长14字符，未发现公共整段尾注；不把文字检测替代语义查重。

项目题材TXT：`/Users/cool/.codex/skill-data/ai-infra-algorithm-prompts/project_topics.txt`，topicId `adc-024-arrow-ipc-stream-decoding`，本项目reserved/building/baseline_ready三个事件，最新revision3。当前登记记录为45事件20项目（含并行会话adc-025新增）；带锁/备份/原子追加/原内容前缀回读，前后哈希及事件全内容见registration-*.json。新增XML查询引擎已补看用途，与本项目列布局/字典存储身份不同。后续并行库变化不在本报告数字内。

题目TXT：唯一库仍1202条，新增0，前后SHA256见prompt-bank-read.json及acceptance.json。全字节解析与序号/状态覆盖通过；模型逐条全文语义排重仍不完整（历史本身含省略摘要），因此不能称两级排重全部通过，也不能称创建前全部资格门槛已齐。格式文档没有归档成候选，不伪报合格。

容量与选择：当前仅证明7模块可运行、这些代表目标未达到全部困难/P6门槛，没有证明指定题材能产12道合格题，也不证明绝对不能。停止正式题集扩建，依用户“无论结果都生成”保留12题研究文档。可以保持研究稿，或同题材重新选择自然核心目标再做先导；改变12题目标、题材或规模等锁定条件前须由用户选择。未自动改号、覆盖旧工程、扩大领域或执行平台提交。

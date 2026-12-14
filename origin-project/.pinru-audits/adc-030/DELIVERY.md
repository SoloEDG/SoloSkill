# adc-030 交付记录

2026-12-12。工程与12题完整文档已交付，但整套不合格。研究12、完整格式12、成文候选0、合格0、平台提交0；10 Feature迭代、2 Bug修复，题面18891B，接近adc020的18999B复杂度参考。题面标签不代表资格。

工程路径 /Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-030；当前根题面adc-030_提示词_1212.md。Python3.9+标准库，真实有限状态多温度采样，7模块端到端。macOS/Linux均8测试通过；API实查、独立Fraction转移和有限长度方差参照可复核，见logs和sources.md。没有把均值、直方图或16次实验当不变量证明。运行make check/demo/bench，Linux无make时用等价Python命令。

当前诊断确有两处可复现错误：合法复合核被passed误拒绝，以及冷槽频率不确定性不符有限相关观测。两个先导从同冻结源码独立隔离实现，各14测试通过，独立数值/时间/Python峰值对照保留；但有效调用仅自记15/12、原始tool-call ID和完整逐字轨迹不足，未通过P6。最终题面补句后没有全目标重跑，不继承旧证据冒充最终验收。10个新机制研究题未独立实现/测量全部目标。

独立读者检查覆盖12题，同轮只对必要补句复核；难度9fail、3pending，无全部H1/H2/H3通过。F3随机辅助密度、F5方向扩充、F9多温观测估计暂有未验证结构，不能以术语/多目标判困难。失败代表题不扩成正式合格集；依用户“无论结果生成文档”要求写齐格式稿。

两级排重：项目初查54事件23项目/24种历史语义，题目库1202现有可见body全状态由独立A/B两人逐批覆盖，截断补读均留覆盖记录。最终12核心又对两半历史及同批核对，未见A雷同；保留通用随机/缓存/身份目标不可换名使用的限制。原库省略文本按现有可见范围判定。公共连续片段66对最长16字符，无公共整段尾注，但文字检测不替代语义审查。最终语义澄清仍为相同核心，报告hash版本关系见acceptance.json。

项目库 /Users/cool/.codex/skill-data/ai-infra-algorithm-prompts/project_topics.txt；topicId adc-030-parallel-tempering-invariant-diagnostics，最新baseline_ready revision4；登记时62事件25项目。初查SHA ff95b6a7f22dd433cfdd00f2b5667a1d54d9f9cdf7fffb0323de94414cb28f68，最终状态追加后SHA 63723e4724c1ab70ab4edf0b0db4e627503bfb39d41300efa4d1eb07388fb71f；每次原子写入/备份/前缀回读及完整事件见registration-*.json。并行新增adc029粒子滤波与本项目固定目标平稳采样不同，已补核，不覆盖不同身份。

登记阶段流程偏差如实保留：首次reserved因并行库更新被哈希guard拒绝，shell未停止而创建空目录并登记building58；未创建源码。补核55..58后追加reserved59、building60，再创建源码；最后baseline_ready62。没有删除、重排旧事件或虚称正常预留顺序，后续依赖命令使用set-e。早期最近项中adc029身份字符串已在最终事件修正为实际ID，不改写历史。

题目TXT仍1202条，新增0，前后SHA 98419cb45f26a90c75ca9029ad21465d9b50c71bcfe645f929f5f9226f45e3db。未获候选资格不归档；题目库没有被项目登记代替或修改。工程snapshot a92812a8a1bb7ec8b9a7418bb6079bf2b7821575a911d9cdcd97350dd4a8800f（17文件），逐文件回读未变；baseline.tar为干净初始源码与正常资料。最终题面SHA 46c7921b734f9f5ca38dd1349bb13a7f8d96ab280ba3a8220c5bfd4352f331f1。隔离证据logs/isolation.log，solver结果/轨迹位于pilot1-result及pilot2-result，独立报告readback.md/readback-final.md/pilots-blind.md。

容量不足的证据是代表题有15/12次有效调用的短解且H3不足，其他研究目标无完整实测，不是声称数学上该题材绝无12题。可以保留此12题研究稿，或在同题材重选更强自然目标再试跑；减少目标题量、变更题材或扩大规模等锁定条件前必须用户选择。没有擅自改号、降低12题目标、扩入无关领域或提交平台。

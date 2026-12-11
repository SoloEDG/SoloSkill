# adc-021 本轮交付与未通过门槛

当前工程是可运行、保留真实数值缺口的基线，12题集合未达标，不能称作合格题集。用户目标12题未改动。等待用户选择调整题材或本轮交付范围；未执行平台提交。

工程：/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-021
当前快照：baseline-contrastive-v2，af542049cef56aa3fbd914d8937fb49546c4fddebc8dc01c0f86ce6014421ac4
Python3.9.6/macOS ARM64及Python3.12.16/Linux aarch64，NumPy2.0.2，实际spawn子进程。八个真实职责模块为身份登记、调度、双塔、交换、目标、梯度归属、Adam状态、完整步检查点；CLI不计模块。架构证据见architecture.md。

## 数量
研究方向12，代表草稿2，完整根题面文档0，成文候选0，合格题0。两个草稿原文位于pilots/R01.md、pilots/R02.md，均为已退研究先导，不作当前题面。tasks=[]，未为凑12题拆尾批/温度/重复字典等子目标。

## 实际验证与失败
macOS make check：16测试通过；Linux同等compileall和unittest：16测试通过，独立复核再次16通过。项目级对照/基准见logs/benchmark-v2-linux.json；完整I/O发送和半帧接收的红绿回归见logs/transport-red.log、logs/check-v2.log。工作进程峰值已包括最终梯度序列化。全零侧输入的三步参数差约0.0032仍存在，见logs/known-zero-gap-v2-*；这是保留的待解缺口，不能因普通测试通过就称已满足所有数值契约。

两个先导从相同v1冻结基线分别独立解题，v1没有作者参考/技能/审计/其他题结果的可读挂载。完整原始轨迹、调用ID和返回均保留在traces/。作者后续验证和审查调用不并入P6。运行时宿主缺失的attempt0没有读取/修改工程，单列为环境启动失败。
R01：独立复算11次有效外层调用，H1/H2/H3均不足困难。R02：24次全部返回，排除纯轮询及按混合诊断解释，有效18–23次，优先口径23；H1待验、H2/H3不足困难。两者都远低于50次。完整的数值/资源及已测故障接受流程通过并不能补足P5/P6，活进程停读/半帧的恢复也未在v1解题结果中合格。详见reviews/BLIND_REVIEW.md、reviews/FINAL_REVIEW.md的逐维理由和逐call_id账本。

参考工程重构为v2后，只重验受影响的I/O、峰值和绝对比较；不继承v1题目的资格。隔离解题成果全部在solutions/，没有合并到源工程。

## 两级TXT
题材库：/Users/cool/.codex/skill-data/ai-infra-algorithm-prompts/project_topics.txt
新topicId：adc-021-distributed-contrastive-training；revision4，baseline_ready；17项目身份/34事件。初次预留前SHA256 de0f7c2f9c76008b184b4c1e6c8cc6f429935434a56e8d4e9b1f9a66d97795f1；最新SHA256 4e707cc65cec0acaf8629fd22c4b2e74b192b1fe5174a5ce8551061161f83303。完整事件前后哈希和原子写入记录见registry-events.jsonl。
题目库保持1202条，新增0。SHA256前后均98419cb45f26a90c75ca9029ad21465d9b50c71bcfe645f929f5f9226f45e3db。已完成研究初筛和相近历史对照；未达到完整12题成文资格，最终逐题题面语义排重/正式归档没有冒充完成。两级状态互不替代。

## 容量结论与调整方案
当前基线和实测目标没有证明12个独立困难题的真实容量；这不是对整个分布式对比学习领域的数学上限断言。最小完整方案已覆盖不等长/空分片和远端梯度，实体多正和低激活两个连贯目标又以11和至多23次有效调用完成已测接受流程；其余槽位存在子目标重叠、已有能力、历史相近或证据不足，不能无依据批量扩写。
调整方案A：用户保留12题目标并允许重新选取更大真实容量题材，重新排重及容量审查，不覆盖本工程。
调整方案B：用户保留当前题材，将本轮范围调整为工程基线、研究记录和失败先导交付；继续保留原始门槛，不把两道先导改标合格。题材/题量变更等待用户选择。

完整结构化记录acceptance.json，源与TXT完整性核验integrity-final.json，所有原始日志logs/，复核原始材料reviews/。平台提交0，未声明平台通过率。

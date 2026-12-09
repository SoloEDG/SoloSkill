# ADC-010 当前容量状态

旧15题全部撤回，原容量登记保存在 `/Users/cool/work/self-project/solo/SoloSkill/origin-project/.pinru-audits/adjustment-20261209/adc-010/historical/capacity.md`。真实内核及连续请求服务的工程验证不证明困难题容量。目标仍为10条0-1、5条Feature、0条Bug，当前合格数0。G1/G4/G6 的原始探测见 `adjustment-20261209/adc-010/qualification/VERDICT.md`；服务扩容后须重新绑定工程快照和缺口。

| 研究槽位 | 目标 | 状态 |
|---|---|---|
| G1 | 多专家加权输出与逐Token身份一致性 | rejected_h3：按所选专家分组的常规方案在实测负载同时更快、更省内存 |
| G2 | 路由器参数训练及负载辅助目标梯度 | research_only_pending；未通过困难验收 |
| G3 | 变长序列填充掩码与有效Token容量守恒 | research_only_pending；未通过困难验收 |
| G4 | 同一逻辑批次分块送入时的全局容量与输出一致性 | research_only_pending_h3：缺口成立，常规分块方案及预算仍待反证 |
| G5 | 持续输入下有界驻留与完整输出 | rejected_or_merge；未通过困难验收 |
| G6 | 真实多进程专家执行中的结果回填与失败收敛 | research_only_pending_h3：进程死亡边界已复现，普通重建池方案仍待反证 |
| G7 | 在线更新专家参数时请求版本一致性 | research_only_pending；未通过困难验收 |
| G8 | 稀疏专家训练中未命中专家的优化器状态一致性 | research_only_pending；未通过困难验收 |
| G9 | 单专家容量溢出后回退到次优候选 | rejected_or_merge；未通过困难验收 |
| G10 | 保存与重载路由实验 | rejected_or_merge；未通过困难验收 |
| F1 | 提高既有按专家分组前向效率 | rejected_or_merge；未通过困难验收 |
| F2 | 压缩专家权重的量化推理 | rejected_or_merge；未通过困难验收 |
| F3 | 不同专家隐层宽度下的共同输出契约 | research_only_pending；未通过困难验收 |
| F4 | 路由分布统计面板 | rejected_or_merge；未通过困难验收 |
| F5 | 近并列分数扰动下路由变化的数值诊断 | rejected_or_merge；未通过困难验收 |

这些条目不是最终题面。缺口操作证据、对应负载常规参考、量化预算、H1–H3反证、全库/平台语义去重及P6轨迹须完成后才可定题。不能将未知CLI参数错误计为能力缺失证据，也不能把内核重建工具调用算入P6。当前单进程连续请求已是基线能力，不再作为新题缺口。

## 当前提示词文档

项目根目录现有 [10 条 0-1 与 5 条 Feature 提示词](../../adc-010/adc-010_提示词_1209.md)，采用标准可用版式，SHA-256 `0c98315dafbb9def9eb41737ed9eea22c9e8b9f43d635039da0786e6e04c53e2`。格式题量已齐；预算、P5、P6 与平台全文排重状态记录在验收文件，尚未计入合格题，TXT 未追加。
